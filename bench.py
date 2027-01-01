import json,time,webbrowser,sys
from urllib import request,error
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
cases=[]
for i,(a,b) in enumerate([(12,17),(20,19),(32,32),(9,11),(50,52),(18,18),(25,29),(30,26),(40,45),(16,14)]):
    loss=[5,20,29,4,58,17,18,33,32,17][i]
    doc=f"产品 P{i} 规格书：标准吞吐 {a} 件/分钟，峰值 {a+6} 件/分钟，支持离线。采购单：标准吞吐至少 {b} 件/分钟，必须支持离线。"
    for level,q,ans in [(1,'标准吞吐是多少？仅填数字',str(a)),(2,'是否满足采购单全部要求？填是或否','是' if a>=b else '否'),(3,f'补充协议：标准吞吐要求改为至少 {b+2}，其余不变。两台并行总标准吞吐扣除每分钟 {loss} 件损耗后能否满足更新要求？填是或否','是' if 2*a-loss>=b+2 else '否')]:
        cases.append((level,doc+q,ans))
roles=['规划：列出需要检查的条件','执行：计算并给出答案','审核：独立重算并纠正答案']
def evaluate(i,mode,call):
    level,q,truth=cases[i]
    steps=[[1],[0,1,2],[[1],[1,2],[0,1,2]][level-1]][mode]
    trace=[]; tokens=0; start=time.monotonic()
    for s in steps:
        prompt=q+'\n'+roles[s]+'。返回 JSON 对象，含 answer（字符串，仅答案，不带单位）和 reason（简短依据）。前序记录：'+json.dumps(trace,ensure_ascii=False)
        data,n=call(prompt)
        tokens+=n
        trace.append(dict(role=roles[s],answer=str(data.get('answer','')).strip(),reason=data.get('reason','')))
    answer=trace[-1]['answer']
    return dict(id=i+1,mode=mode,question=q,truth=truth,answer=answer,issue='' if answer==truth else ('缺少答案' if not answer else '答案不符，需复核'),tokens=tokens,seconds=round(time.monotonic()-start,2),trace=trace)
def model(key,prompt):
    body=dict(model='deepseek-flash',thinking={'type':'disabled'},messages=[dict(role='user',content=prompt)],response_format={'type':'json_object'},max_tokens=320)
    req=request.Request('https://api.deepseek.com/chat/completions',json.dumps(body).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with request.urlopen(req,timeout=60) as r:
        d=json.load(r)
    return json.loads(d['choices'][0]['message']['content']),d['usage']['total_tokens']
class Handler(BaseHTTPRequestHandler):
    def send(self,b,m):
        self.send_response(200);self.send_header('Content-Type',m+'; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
    def do_GET(self):
        self.send(Path(__file__).with_name('index.html').read_bytes(),'text/html')
    def do_POST(self):
        if self.headers.get('Origin')!='http://127.0.0.1:8765' or self.headers.get('Host')!='127.0.0.1:8765' or self.headers.get('Content-Type')!='application/json':
            return self.send_error(403)
        try:
            p=json.loads(self.rfile.read( min(4096,int(self.headers['Content-Length'])) ))
            key=p['key'].strip()
            if not key: raise ValueError()
            result=evaluate(p['i'],p['mode'],lambda q:model(key,q))
        except error.HTTPError as e: result={'error':{401:'密钥无效',402:'余额不足',429:'请求受限'}.get(e.code,'接口错误 '+str(e.code))}
        except Exception: result={'error':'请求未完成，请检查网络、密钥或模型返回格式。'}
        self.send(json.dumps(result).encode(),'application/json')
if __name__=='__main__':
    if '--test' in sys.argv:
        rows=[evaluate(i,m,lambda q:({'answer':'测试'},1)) for i in range(30) for m in range(3)]
        assert [sum(r['tokens'] for r in rows if r['mode']==m) for m in range(3)]==[30,90,60]
        assert all(r['issue'] for r in rows)
        print('90 routing tests OK')
    else:
        server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
        if '--silent' not in sys.argv:webbrowser.open('http://127.0.0.1:8765')
        server.serve_forever()




