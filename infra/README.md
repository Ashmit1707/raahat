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

## Deploy the relief service and host the PWA

Run `python infra/prepare.py` from the repository root first. It builds the Lambda package and bundles the fictional demo seed (`seed.mjs`), which the Lambda serves when `RAAHAT_SEED=demo`. Then deploy from `infra` with `-c relief=true` and one hosting mode:

| Mode | Flag | Result |
| --- | --- | --- |
| CloudFront | none | Private S3 bucket behind CloudFront. New accounts need AWS Support to verify them for CloudFront first. Deploy again with `-c appUrl=https://<WebDomain>/` so Cognito accepts the site. |
| EC2 | `-c host=ec2` | One t3.micro with an Elastic IP. Caddy serves the PWA at `https://<ip-with-dashes>.sslip.io/` with a Let's Encrypt certificate and forwards `/api/*` to API Gateway. Cognito accepts that URL automatically. Output `WebUrl` is the link. |
| API only | `-c cdn=false` | No hosting. Run the PWA locally with `RAAHAT_API_ORIGIN=<ApiUrl>` and `vite preview --host 127.0.0.1 --port 5173`. |

Keep the same flag on every later deploy: switching modes deletes the other mode's hosting, and the EC2 link changes if its Elastic IP is released.

Build the PWA with `VITE_SHARED=1` and the three Cognito outputs, then run `aws s3 sync web/dist s3://<WebBucket> --delete`. CloudFront serves the bucket directly. The EC2 server copies it every minute.

### Summary model and OpenRouter fallback

Coordinator summaries try Amazon Bedrock (`zai.glm-4.7-flash`) first. If Bedrock fails for any reason, such as no quota, no model access or an outage, the Lambda sends the same request once to OpenRouter (`z-ai/glm-4.7-flash` by default; change it with `-c openrouterModel=<id>`). If both fail, the board shows its fixed sentences.

The deploy creates the secret named in the `OpenRouterKeySecret` output with the value `not-set`. In the Secrets Manager console, choose **Retrieve secret value → Edit → Plaintext** and replace it with your OpenRouter key. No redeploy is needed, and later deploys keep the stored key. Set a credit limit on the key. The facts sent contain no callers, numbers or IDs.

## Access to the hosted API

The [API Gateway JWT authorizer](relief.ts) checks Cognito tokens against the pool issuer and app client ID for `/api/coordinator/{proxy+}` and `/api/providers/discover`. The [Lambda service](../discovery/service.py) also requires an access token and membership in the `coordinators` group. Public routes allow incident browsing, report submission, report status checks and pledges without coordinator sign-in. The browser gate controls the interface. The pool is retained on stack removal.
