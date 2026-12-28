cd /home/user/mo/b; export NODE_PATH=$PWD/node_modules
npx esbuild ../src/core.mjs --bundle --minify --format=iife --global-name=MO --outfile=../public/core.js --log-level=error
npx esbuild ../src/core.mjs --bundle --format=cjs --platform=node --outfile=/tmp/mo-core.cjs --log-level=error
export NODE_PATH;[ -f ../src/scene.js ] && npx esbuild ../src/scene.js --bundle --minify --format=iife --outfile=../public/scene.js --log-level=error; ls -la ../public
