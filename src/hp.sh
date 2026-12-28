cd /home/user/pc/b; NODE_PATH=$PWD/node_modules npx esbuild ../src/hp.js --bundle --outfile=../public/hp.js --log-level=error; echo '<body style="margin:0"><script src="hp.js"></script>' > ../public/hp.html
cat > /tmp/hp.cjs <<'X'
const{chromium}=require('/opt/node22/lib/node_modules/playwright');(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1500,height:560}});p.on('pageerror',e=>console.log(e.message));await p.goto('http://127.0.0.1:8164/hp.html');await p.waitForFunction(()=>document.title==='ok',{timeout:60000});await p.screenshot({path:'/tmp/hp.png'});await b.close()})()
X
node /tmp/hp.cjs
