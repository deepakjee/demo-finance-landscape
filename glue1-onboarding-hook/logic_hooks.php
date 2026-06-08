<?php
// SuiteCRM logic hook registration for the Contacts module.
// Belongs at: public/legacy/custom/modules/Contacts/logic_hooks.php
if (!defined('sugarEntry') || !sugarEntry) die('Not A Valid Entry Point');

$hook_version = 1;
$hook_array = isset($hook_array) ? $hook_array : array();
$hook_array['after_save'] = isset($hook_array['after_save']) ? $hook_array['after_save'] : array();

$hook_array['after_save'][] = array(
    1,
    'Create Fineract banking client on contact save',
    'custom/modules/Contacts/FineractOnboardHook.php',
    'FineractOnboardHook',
    'createFineractClient',
);
