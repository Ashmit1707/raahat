import { App } from 'aws-cdk-lib'
import { CognitoStack } from './cognito-stack'

const app = new App()
const domainPrefix = app.node.tryGetContext('domainPrefix') as string | undefined
if (!domainPrefix || !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(domainPrefix)) {
  throw new Error('Supply a unique Cognito domain prefix with -c domainPrefix=raahat-your-suffix')
}
new CognitoStack(app, 'RaahatCognito', { domainPrefix,
  appUrls: app.node.tryGetContext('appUrl') ? [app.node.tryGetContext('appUrl')] : [],
})
