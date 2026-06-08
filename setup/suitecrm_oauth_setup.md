# SuiteCRM V8 REST API OAuth2 setup (only needed if you later RUN the estate)

Option B is code-only, so you do not need this to demo Sage. Kept for when you
move to a running build. Generate OAuth2 keys under Api/V8/OAuth2 (openssl
genrsa/rsa, chmod 600, chown the web user), create a Password-grant client in
Admin -> OAuth2 Clients and Tokens, then token via POST /Api/access_token.
