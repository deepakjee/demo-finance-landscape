<?php
// SuiteCRM after_save hook: create a Fineract banking client when a Contact is saved.
// Belongs at: public/legacy/custom/modules/Contacts/FineractOnboardHook.php
if (!defined('sugarEntry') || !sugarEntry) die('Not A Valid Entry Point');

class FineractOnboardHook
{
    private $baseUrl = 'https://fineract:8443/fineract-provider/api/v1';
    private $user    = 'mifos';
    private $pass    = 'password';
    private $tenant  = 'default';

    public function createFineractClient($bean, $event, $arguments)
    {
        if (!empty($bean->description) && strpos($bean->description, 'FineractClientId:') !== false) {
            return; // already linked
        }

        $payload = array(
            'officeId'       => 1,
            'legalFormId'    => 1,
            'firstname'      => $bean->first_name ?: 'Unknown',
            'lastname'       => $bean->last_name ?: 'Contact',
            'active'         => true,
            'activationDate' => date('d F Y'),
            'dateFormat'     => 'dd MMMM yyyy',
            'locale'         => 'en',
        );

        $ch = curl_init($this->baseUrl . '/clients');
        curl_setopt_array($ch, array(
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_POST           => true,
            CURLOPT_POSTFIELDS     => json_encode($payload),
            CURLOPT_USERPWD        => $this->user . ':' . $this->pass,
            CURLOPT_SSL_VERIFYPEER => false,
            CURLOPT_SSL_VERIFYHOST => 0,
            CURLOPT_HTTPHEADER     => array(
                'Content-Type: application/json',
                'Fineract-Platform-TenantId: ' . $this->tenant,
            ),
        ));
        $resp = curl_exec($ch);
        $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
        curl_close($ch);

        if ($code >= 200 && $code < 300) {
            $data = json_decode($resp, true);
            $clientId = isset($data['clientId']) ? $data['clientId'] : (isset($data['resourceId']) ? $data['resourceId'] : null);
            $bean->description = trim(($bean->description ?: '') . "\nFineractClientId:" . $clientId);
            $bean->save();
        } else {
            $GLOBALS['log']->error("FineractOnboardHook: Fineract returned HTTP $code: $resp");
        }
    }
}
