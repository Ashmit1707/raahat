# Coordinator sign-in infrastructure

This CDK app defines an admin-provisioned Cognito user pool, public OAuth client, managed login and a `coordinators` group. The application uses the authorization code grant with PKCE. No credentials belong in the frontend.

## Review locally

From this directory, run:

```sh
npm install
npm run typecheck
npm run synth -- -c domainPrefix=raahat-your-unique-suffix
```

Synth produces a CloudFormation template without deploying it. The stack supports the root callback and logout URLs on localhost and 127.0.0.1, ports 4188 and 5173. A reusable stack consumer can add HTTPS root URLs through `appUrls`.

## When authorized to provision AWS

Managed login uses the Cognito Essentials plan. Confirm the budget and region before deploying. Review the CDK template and diff first. Once deployed, an administrator can create a coordinator in the Cognito console, add the user to the `coordinators` group, and securely provide the temporary password. The user changes that password in managed login. Public registration is disabled.

Copy `web/.env.example` to `web/.env.local` and fill in the three public identifiers from stack outputs:

| Environment variable | Stack output |
| --- | --- |
| VITE_COGNITO_ISSUER | ViteCognitoIssuer |
| VITE_COGNITO_CLIENT_ID | ViteCognitoClientId |
| VITE_COGNITO_DOMAIN | ViteCognitoDomain |

Start Vite again after configuration changes. Open the control room or handover route and use the assigned account. Without valid settings, protected views stay locked.

The browser gate controls access to the fictional simulation interface. For a future real data API, verify the Cognito access token signature, issuer, client ID, expiration, token use, and coordinator group on the server for each protected request. The pool is retained on stack removal.
