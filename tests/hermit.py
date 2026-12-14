"""Run as hermes in the add-on with the Hermit plugin installed but stopped.
Exercises isolated pairing state, real TLS proxy and unauthenticated API routing.
"""
import http.client, json, os, secrets, socket, ssl, subprocess, tempfile, time
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'hermes/rootfs'
plugin = Path('/data/plugins/hermit/bridge')
assert os.getuid() != 0 and plugin.is_dir()
with socket.socket() as check:
    check.bind(('127.0.0.1', 8650))
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    data = p / '.hermes'
    data.mkdir()
    (data / '.env').write_text('API_SERVER_KEY=' + secrets.token_hex(32) + '\n')
    domain = 'localhost:18444'
    (p / 'origin').write_text('https://' + domain)
    env = dict(os.environ, HOME=tmp, HERMES_HOME=str(data), PYTHONPATH='/opt/hermes')
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout','key','-out','crt','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost','-days','1'], cwd=p, stderr=subprocess.DEVNULL, check=True)
    (p/'tls.conf').write_text(f'ssl_certificate {p}/crt; ssl_certificate_key {p}/key; set $webapp_host localhost:18443;')
    template = (root/'etc/nginx/hermit.template').read_text().replace('HOST_PORT',domain).replace('/run/ha-webapp',tmp).replace('listen 8444','listen 127.0.0.1:18444')
    conf = (root/'etc/nginx/nginx.conf').read_text().replace('/run/ha-webapp',tmp).replace('/run/nginx.pid',tmp+'/pid').replace('listen 8443','listen 127.0.0.1:18443').replace('/dev/stderr',tmp+'/errors').replace('http {',f'http {{ client_body_temp_path {p}/body; proxy_temp_path {p}/proxy; fastcgi_temp_path {p}/fast; uwsgi_temp_path {p}/uw; scgi_temp_path {p}/sc;')
    (p/'nginx.conf').write_text(conf)
    cmd = ['nginx','-p',tmp,'-c',str(p/'nginx.conf'),'-e',str(p/'errors'),'-g','daemon off;']
    subprocess.run(cmd+['-t'],check=True)
    ctx = ssl.create_default_context(cafile=str(p/'crt'))
    def request(path, status, body=None, headers=None):
        c = http.client.HTTPSConnection('localhost',18444,context=ctx,timeout=5)
        c.request('POST' if body else 'GET',path,body,headers or {})
        r = c.getresponse(); result = r.read(); c.close()
        assert r.status == status, (path,r.status)
        return result
    def start(conf):
        (p/'hermit-server.conf').write_text(conf)
        nginx = subprocess.Popen(cmd); time.sleep(.4)
        assert nginx.poll() is None, (p/'errors').read_text()
        return nginx
    nginx = start(template)
    try: request('/app/health',403)
    finally: nginx.terminate(); nginx.wait()
    bridge = subprocess.Popen(['/opt/hermes/.venv/bin/python3',str(plugin/'hermes_app_bridge.py')],env=env)
    try:
        time.sleep(2); assert bridge.poll() is None
        nginx = start(template.replace('deny all;', 'allow 127.0.0.1; deny all;'))
        try:
            request('/app/health',403,headers={'Host':'wrong.invalid'})
            request('/app/health',200); request('/app/bots',401); request('/v1/models',401)
            helper = (root/'usr/local/bin/hermit-pair').read_text().replace('/run/ha-hermit',tmp).replace('HERMES_HOME=/data','HERMES_HOME='+str(data))
            code = subprocess.check_output(['sh','-c',helper],env=env,text=True).split()[-1]
            payload = json.dumps({'code':code,'device':{'name':'test'}})
            paired = json.loads(request('/app/pair/claim',200,payload))
            assert paired['url']=='https://'+domain and paired['bots']
            request('/app/pair/claim',401,payload)
            request('/app/bots',200,headers={'Authorization':'Bearer '+paired['token']})
            assert json.loads(request('/app/status',200,headers={'Authorization':'Bearer '+paired['token']}))['hermes']['compatible']
            print('PASS: TLS, ACL, host, API auth, bridge auth, one-time pairing and device access')
        finally: nginx.terminate(); nginx.wait()
    finally: bridge.terminate(); bridge.wait()
