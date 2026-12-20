import { relief } from './relief'
import { CfnOutput, Duration, RemovalPolicy, Stack, type StackProps } from 'aws-cdk-lib'
import {
  CfnManagedLoginBranding, CfnUserPoolClient, CfnUserPoolGroup, CfnUserPoolDomain,
  UserPool, UserPoolClient, OAuthScope, FeaturePlan
} from 'aws-cdk-lib/aws-cognito'
import type { Construct } from 'constructs'

export interface CognitoStackProps extends StackProps {
  domainPrefix: string
  appUrls?: string[]
}

export const localAppUrls = [
  'http://localhost:4188/', 'http://127.0.0.1:4188/',
  'http://localhost:5173/', 'http://127.0.0.1:5173/'
]

export class CognitoStack extends Stack {
  constructor(scope: Construct, id: string, props: CognitoStackProps) {
    super(scope, id, props)
    const urls = [...localAppUrls, ...(props.appUrls ?? [])]
    const pool = new UserPool(this, 'CoordinatorPool', {
      userPoolName: 'raahat-coordinators',
      selfSignUpEnabled: false,
      signInAliases: { username: true },
      featurePlan: FeaturePlan.ESSENTIALS,
      removalPolicy: RemovalPolicy.RETAIN,
      passwordPolicy: {
        minLength: 12,
        requireDigits: true,
        requireLowercase: true,
        requireUppercase: true,
        requireSymbols: true,
      },
    })
    const client = new UserPoolClient(this, 'CoordinatorClient', {
      userPool: pool,
      userPoolClientName: 'raahat-pwa',
      generateSecret: false,
      preventUserExistenceErrors: true,
      enableTokenRevocation: true,
      authFlows: {},
      accessTokenValidity: Duration.minutes(60),
      idTokenValidity: Duration.minutes(60),
      refreshTokenValidity: Duration.days(1),
      oAuth: {
        flows: { authorizationCodeGrant: true },
        scopes: [OAuthScope.OPENID],
        callbackUrls: urls,
        logoutUrls: urls,
      },
    })
    new CfnUserPoolGroup(this, 'Coordinators', {
      userPoolId: pool.userPoolId,
      groupName: 'coordinators',
      description: 'Approved Raahat relief drill coordinators',
    })
    const domain = new CfnUserPoolDomain(this, 'ManagedLoginDomain', {
      domain: props.domainPrefix,
      userPoolId: pool.userPoolId,
      managedLoginVersion: 2,
    })
    const hosted = this.node.tryGetContext('relief') === 'true'
      ? relief(this, pool.userPoolProviderUrl, client.userPoolClientId) : undefined
    if (hosted) {
      // The EC2 address is only known at deploy time, so it joins the sign-in URLs here.
      const cfn = client.node.defaultChild as CfnUserPoolClient
      cfn.callbackUrLs = [...urls, hosted]
      cfn.logoutUrLs = [...urls, hosted]
    }
    const branding = new CfnManagedLoginBranding(this, 'ManagedLoginBranding', {
      userPoolId: pool.userPoolId,
      clientId: client.userPoolClientId,
      useCognitoProvidedValues: true,
    })
    branding.addDependency(domain)
    new CfnOutput(this, 'UserPoolId', { value: pool.userPoolId })
    new CfnOutput(this, 'ViteCognitoIssuer', { value: pool.userPoolProviderUrl })
    new CfnOutput(this, 'ViteCognitoClientId', { value: client.userPoolClientId })
    new CfnOutput(this, 'ViteCognitoDomain', {
      value: `https://${props.domainPrefix}.auth.${this.region}.amazoncognito.com`,
    })
  }
}
