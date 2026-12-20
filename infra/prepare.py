"""Build the Linux Lambda package and synthesize CDK without deploying."""
import os
from pathlib import Path
import shutil
import subprocess

os.chdir(Path(__file__).parent)
target = Path('.package')
target.mkdir(exist_ok=True)
subprocess.run(['uv','pip','install','--target',str(target),'--python-platform','x86_64-manylinux_2_28',
                '--python-version','3.12','--only-binary',':all:','-r','../discovery/requirements.txt'],check=True)
for name in ('service.py','main.py','forecast.py','brief.py','providers.json'):
    shutil.copyfile(Path('../discovery')/name,target/name)
subprocess.run(['node','seed.mjs',str(target/'seed.json')],check=True)
shutil.rmtree(target/'planner',ignore_errors=True)
shutil.copytree('../planner',target/'planner',ignore=shutil.ignore_patterns('test_*','__pycache__','.*','*.md'))
subprocess.run(['node','--import','tsx','app.ts'],check=True,env={
    **os.environ,'CDK_CONTEXT_JSON':'{"domainPrefix":"raahat-local-review","relief":"true"}',
    'CDK_OUTDIR':'cdk.out','AWS_EC2_METADATA_DISABLED':'true'})

