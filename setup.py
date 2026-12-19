"""Prepare the local Windows runtime without starting any listeners."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.request
import zipfile

os.chdir(Path(__file__).parent)
python = Path('discovery/.venv/Scripts/python.exe')
if not python.exists():
    subprocess.run(['uv','venv','--python','3.12','discovery/.venv'],check=True)
subprocess.run(['uv','pip','install','--python',str(python),'-r','discovery/requirements.txt',
                'pytest','httpx','jdk4py==25.0.5.1','botocore[crt]','twilio>=9,<10',
                'websockets>=14','aws-sdk-transcribe-streaming==0.15.0'],check=True)
subprocess.run(['npm.cmd','--prefix','web','ci'],check=True)
target = Path(os.environ['LOCALAPPDATA'])/'Raahat'/'db'
url = 'https://s3.us-west-2.amazonaws.com/dynamodb-local/dynamodb_local_latest.zip'
if not (target/'DynamoDBLocal.jar').exists():
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp)/'db.zip'
        urllib.request.urlretrieve(url,archive)
        checksum = urllib.request.urlopen(url+'.sha256',timeout=15).read().decode().split()[0]
        if hashlib.sha256(archive.read_bytes()).hexdigest() != checksum:
            raise ValueError('DynamoDB Local checksum mismatch')
        with zipfile.ZipFile(archive) as package:
            package.extractall(target)

