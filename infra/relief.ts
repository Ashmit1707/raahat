import { CfnOutput, Duration, SecretValue, Stack, aws_apigatewayv2 as gateway, aws_cloudfront as cf,
  aws_cloudfront_origins as origins, aws_cloudwatch as cw, aws_dynamodb as db,
  aws_iam as iam, aws_lambda as lambda, aws_logs as logs, aws_s3 as s3,
  aws_secretsmanager as sm } from 'aws-cdk-lib'
import { HttpJwtAuthorizer } from 'aws-cdk-lib/aws-apigatewayv2-authorizers'
import { HttpLambdaIntegration } from 'aws-cdk-lib/aws-apigatewayv2-integrations'
import { ec2Host } from './ec2-host'

/** Returns the hosted site URL when it is only known at deploy time, so Cognito can accept it. */
export function relief(stack:Stack,issuer:string,clientId:string):string|undefined {
  const table = new db.Table(stack,'Relief',{
    partitionKey:{name:'id',type:db.AttributeType.STRING}, billingMode:db.BillingMode.PAY_PER_REQUEST,
  })
  const group = new logs.LogGroup(stack,'ApiLogs',{retention:logs.RetentionDays.ONE_WEEK})
  // Keys the hash of callers' numbers. Changing it only stops old and new reports of one caller from joining.
  const secret = new sm.Secret(stack,'CallerKey',{generateSecretString:{passwordLength:48,excludePunctuation:true}})
  const fn = new lambda.Function(stack,'ReliefService',{
    runtime:lambda.Runtime.PYTHON_3_12,handler:'service.handler',code:lambda.Code.fromAsset('.package'),
    timeout:Duration.seconds(26),memorySize:512,logGroup:group,
    environment:{RELIEF_TABLE:table.tableName,RAAHAT_MODE:'live',RAAHAT_DIRECTORY:'/var/task/providers.json',
      RELIEF_SECRET:secret.secretValue.unsafeUnwrap(),RAAHAT_LLM:'on',RAAHAT_SEED:'demo'},
  })
  table.grant(fn,'dynamodb:GetItem','dynamodb:PutItem')
  fn.addToRolePolicy(new iam.PolicyStatement({actions:['geo-places:SearchNearby','geo-routes:CalculateRouteMatrix'],resources:['*']}))
  // Summaries for the coordinator. The model is the one named in discovery/brief.py.
  fn.addToRolePolicy(new iam.PolicyStatement({actions:['bedrock:InvokeModel'],
    resources:['arn:'+stack.partition+':bedrock:'+stack.region+'::foundation-model/zai.glm-4.7-flash']}))
  // If Bedrock fails, summaries go once to OpenRouter. Store the key in this secret in place of not-set.
  // Later deploys leave a stored key alone. Choose another model with -c openrouterModel=<id>.
  const openrouterKey = new sm.Secret(stack,'OpenRouterKey',{
    description:'OpenRouter API key for the Raahat summary fallback. Replace not-set with the key.',
    secretStringValue:SecretValue.unsafePlainText('not-set')})
  openrouterKey.grantRead(fn)
  fn.addEnvironment('OPENROUTER_SECRET_ARN',openrouterKey.secretArn)
  fn.addEnvironment('OPENROUTER_FALLBACK_MODEL',stack.node.tryGetContext('openrouterModel') ?? 'z-ai/glm-4.7-flash')
  new CfnOutput(stack,'OpenRouterKeySecret',{value:openrouterKey.secretName})
  new cw.Alarm(stack,'ServiceErrors',{metric:fn.metricErrors({period:Duration.minutes(5)}),
    threshold:1,evaluationPeriods:1,treatMissingData:cw.TreatMissingData.NOT_BREACHING})
  const api = new gateway.HttpApi(stack,'Api')
  const integration = new HttpLambdaIntegration('ReliefHandler',fn)
  const authorizer = new HttpJwtAuthorizer('Coordinator',issuer,{jwtAudience:[clientId]})
  for (const path of ['/api/reports','/api/reports/{id}/status','/api/incidents','/api/offers'])
    api.addRoutes({path,methods:[path.endsWith('status')||path.endsWith('incidents')?gateway.HttpMethod.GET:gateway.HttpMethod.POST],integration})
  for (const path of ['/api/coordinator/{proxy+}','/api/providers/discover'])
    api.addRoutes({path,methods:[gateway.HttpMethod.ANY],integration,authorizer})
  new CfnOutput(stack,'ApiUrl',{value:api.apiEndpoint})
  // New accounts cannot create CloudFront until AWS Support verifies them. Meanwhile deploy with
  // -c host=ec2 (one EC2 instance with HTTPS) or -c cdn=false (API only, run the PWA locally).
  if (stack.node.tryGetContext('host') === 'ec2') return ec2Host(stack,api.apiId+'.execute-api.'+stack.region+'.'+stack.urlSuffix)
  if (stack.node.tryGetContext('cdn') === 'false') return
  const bucket = new s3.Bucket(stack,'WebAssets',{blockPublicAccess:s3.BlockPublicAccess.BLOCK_ALL,enforceSSL:true})
  const distribution = new cf.Distribution(stack,'Web',{
    defaultRootObject:'index.html',
    defaultBehavior:{origin:origins.S3BucketOrigin.withOriginAccessControl(bucket),
      cachePolicy:cf.CachePolicy.CACHING_DISABLED,viewerProtocolPolicy:cf.ViewerProtocolPolicy.REDIRECT_TO_HTTPS},
    additionalBehaviors:{'api/*':{origin:new origins.HttpOrigin(api.apiId+'.execute-api.'+stack.region+'.'+stack.urlSuffix),
      allowedMethods:cf.AllowedMethods.ALLOW_ALL,cachePolicy:cf.CachePolicy.CACHING_DISABLED,
      originRequestPolicy:cf.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
      viewerProtocolPolicy:cf.ViewerProtocolPolicy.HTTPS_ONLY}},
  })
  new CfnOutput(stack,'WebBucket',{value:bucket.bucketName})
  new CfnOutput(stack,'WebDomain',{value:distribution.distributionDomainName})
  return undefined
}
