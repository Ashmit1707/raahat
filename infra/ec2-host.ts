import { CfnOutput, Fn, Stack, aws_ec2 as ec2, aws_iam as iam, aws_s3 as s3 } from 'aws-cdk-lib'

const caddy = { version:'2.11.9',
  sha512:'0e85544340290a16ce4bfb76fe7d65e9de1bf3a6e67f5ccfff30b30d27ea4c73e078077b7bf3e58ae60b6b12e44327705287059c775bca5782e8ee85ea7edd75' }

/**
 * Hosts the PWA on one EC2 instance when CloudFront is unavailable. Caddy serves web/dist over HTTPS at
 * <elastic-ip>.sslip.io with a Let's Encrypt certificate and forwards /api/* to API Gateway.
 * Upload web/dist to the WebBucket output; the instance copies it every minute. Returns the site URL.
 */
export function ec2Host(stack:Stack, apiHost:string):string {
  const vpc = new ec2.Vpc(stack,'WebVpc',{maxAzs:1,natGateways:0,
    subnetConfiguration:[{name:'public',subnetType:ec2.SubnetType.PUBLIC,cidrMask:24}]})
  const sg = new ec2.SecurityGroup(stack,'WebServer',{vpc,description:'Raahat PWA over HTTP and HTTPS only'})
  sg.addIngressRule(ec2.Peer.anyIpv4(),ec2.Port.tcp(80),'HTTP for redirects and certificate checks')
  sg.addIngressRule(ec2.Peer.anyIpv4(),ec2.Port.tcp(443),'HTTPS')
  const bucket = new s3.Bucket(stack,'WebAssets',{blockPublicAccess:s3.BlockPublicAccess.BLOCK_ALL,enforceSSL:true})
  const role = new iam.Role(stack,'WebServerRole',{assumedBy:new iam.ServicePrincipal('ec2.amazonaws.com'),
    managedPolicies:[iam.ManagedPolicy.fromAwsManagedPolicyName('AmazonSSMManagedInstanceCore')]})
  bucket.grantRead(role)
  const ip = new ec2.CfnEIP(stack,'WebIp',{domain:'vpc'})
  const host = Fn.join('',[Fn.join('-',Fn.split('.',ip.attrPublicIp,4)),'.sslip.io'])

  const userData = ec2.UserData.forLinux()
  userData.addCommands(
    'set -euxo pipefail',
    `cd /tmp && curl -fsSLo caddy.tgz https://github.com/caddyserver/caddy/releases/download/v${caddy.version}/caddy_${caddy.version}_linux_amd64.tar.gz`,
    `echo '${caddy.sha512}  caddy.tgz' | sha512sum -c -`,
    'tar -xzf caddy.tgz caddy && install -m 755 caddy /usr/local/bin/caddy',
    'id caddy || useradd --system --home-dir /var/lib/caddy --create-home --shell /sbin/nologin caddy',
    'mkdir -p /srv/raahat /etc/caddy',
    `cat > /etc/caddy/Caddyfile <<'EOF'
${host} {
	encode gzip
	handle /api/* {
		reverse_proxy https://${apiHost} {
			header_up Host {upstream_hostport}
		}
	}
	handle {
		root * /srv/raahat
		@fresh path / /index.html /sw.js /manifest.webmanifest
		header @fresh Cache-Control "no-cache"
		try_files {path} /index.html
		file_server
	}
}
EOF`,
    `cat > /etc/systemd/system/caddy.service <<'EOF'
[Unit]
Description=Caddy serving the Raahat PWA
After=network-online.target
Wants=network-online.target
[Service]
User=caddy
Group=caddy
Environment=XDG_DATA_HOME=/var/lib/caddy XDG_CONFIG_HOME=/var/lib/caddy
ExecStart=/usr/local/bin/caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
Restart=on-failure
AmbientCapabilities=CAP_NET_BIND_SERVICE
[Install]
WantedBy=multi-user.target
EOF`,
    `cat > /etc/systemd/system/raahat-sync.service <<'EOF'
[Unit]
Description=Copy the Raahat PWA from S3
[Service]
Type=oneshot
ExecStart=/usr/bin/aws s3 sync s3://${bucket.bucketName} /srv/raahat --delete --region ${stack.region} --only-show-errors
EOF`,
    `cat > /etc/systemd/system/raahat-sync.timer <<'EOF'
[Unit]
Description=Copy the Raahat PWA from S3 every minute
[Timer]
OnBootSec=30
OnUnitActiveSec=60
[Install]
WantedBy=timers.target
EOF`,
    'systemctl daemon-reload',
    'systemctl enable --now raahat-sync.timer caddy',
  )

  const instance = new ec2.Instance(stack,'WebServerInstance',{vpc,securityGroup:sg,role,userData,
    userDataCausesReplacement:true,requireImdsv2:true,associatePublicIpAddress:true,
    vpcSubnets:{subnetType:ec2.SubnetType.PUBLIC},
    instanceType:ec2.InstanceType.of(ec2.InstanceClass.T3,ec2.InstanceSize.MICRO),
    machineImage:ec2.MachineImage.latestAmazonLinux2023(),
    blockDevices:[{deviceName:'/dev/xvda',volume:ec2.BlockDeviceVolume.ebs(8,{encrypted:true})}]})
  new ec2.CfnEIPAssociation(stack,'WebIpAssociation',{allocationId:ip.attrAllocationId,instanceId:instance.instanceId})

  const url = Fn.join('',['https://',host,'/'])
  new CfnOutput(stack,'WebBucket',{value:bucket.bucketName})
  new CfnOutput(stack,'WebUrl',{value:url})
  new CfnOutput(stack,'WebServerId',{value:instance.instanceId})
  return url
}
