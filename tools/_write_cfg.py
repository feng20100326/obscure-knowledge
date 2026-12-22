import io, json, os
p = 'config/agent-client.json'
os.makedirs('config', exist_ok=True)
d = {
  "clients": {
    "obscure-knowledge": {
      "command": "node",
      "args": ["${__dirname}/../mcp/server.mjs"],
      "env": {"OBSCURE_SITE": "https://feng20100326.github.io/obscure-knowledge"}
    }
  }
}
io.open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2)+'\n')
print('written', p)
