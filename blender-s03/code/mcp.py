"""Drive the official Blender Lab MCP add-on (projects.blender.org/lab/blender_mcp) running on the Beast.
The add-on serves a TCP socket on 127.0.0.1:9876 inside a persistent Blender; this sends it the same
{"type":"execute","code":...}\\0 request the MCP server's tools send, through the Beast bridge.
  python3 tools/mcp.py start            # launch a persistent background Blender with the MCP server
  python3 tools/mcp.py exec file.py     # run code in it (returns result/stdout)
  python3 tools/mcp.py tool NAME [args] # run one of the add-on's own *_toolcode modules (e.g. get_objects_summary)"""
import sys, json, base64, os
sys.path.insert(0, os.path.dirname(__file__)); import beast
BL = beast.BL
TOOLS = '/root/workspace/blender-shorts/vendor/blender_mcp/mcp/blmcp/tools'

def start(port=9876):
    ps = rf'''
try {{ Invoke-RestMethod -Method Post http://127.0.0.1:8189/free -ContentType 'application/json' -Body '{{"unload_models":true,"free_memory":true}}' | Out-Null }} catch {{}}
$c = Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue
if ($c) {{ "ALREADY pid=" + $c.OwningProcess; exit }}
Start-Process -WindowStyle Hidden -FilePath '{BL}' -ArgumentList '--background','--online-mode','--command','blender_mcp','--port','{port}' -RedirectStandardOutput 'E:\blender\mcp\server.log' -RedirectStandardError 'E:\blender\mcp\server.err'
Start-Sleep 8; $c = Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue; if ($c) {{ "STARTED pid=" + $c.OwningProcess }} else {{ "FAILED"; Get-Content E:\blender\mcp\server.log -Tail 20; Get-Content E:\blender\mcp\server.err -Tail 20 }}
'''
    return beast.run('mcp-start', ps, 120)

def execute(code, timeout=900, port=9876):
    req = json.dumps({"type": "execute", "code": code, "strict_json": False}) + "\0"
    b64 = base64.b64encode(req.encode()).decode()
    ps = rf'''
$b=[Convert]::FromBase64String('{b64}')
$cl=New-Object Net.Sockets.TcpClient; $cl.ReceiveTimeout={timeout*1000}; $cl.Connect('127.0.0.1',{port}); $s=$cl.GetStream(); $s.Write($b,0,$b.Length); $s.Flush()
$ms=New-Object IO.MemoryStream; $buf=New-Object byte[] 65536
while($true){{ $n=$s.Read($buf,0,$buf.Length); if($n -le 0){{break}}; $ms.Write($buf,0,$n); if($buf[$n-1] -eq 0){{break}} }}
$cl.Close(); 'RESP:' + [Convert]::ToBase64String($ms.ToArray())
'''
    out = beast.run('mcp-exec', ps, timeout + 60) or ''
    if 'RESP:' not in out or not out.split('RESP:',1)[1].strip(): return {'status': 'bridge-error', 'message': out[-2000:]}
    raw = base64.b64decode(out.split('RESP:', 1)[1].split()[0]).split(b'\0')[0]
    return json.loads(raw)

def tool(name, **kw):
    """Run the add-on project's own tool code (e.g. get_objects_summary) with keyword args."""
    src = open(f'{TOOLS}/{name}_toolcode.py').read()
    return execute(src + f"\nresult = {name}(**{kw!r})" if f'def {name}(' in src else src)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'start': print(start())
    elif a[0] == 'exec': r = execute(open(a[1]).read()); print(json.dumps(r, indent=1)[:6000])
    elif a[0] == 'code': r = execute(a[1]); print(json.dumps(r, indent=1)[:6000])
