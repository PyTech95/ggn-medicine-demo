cd /home/user/ds/b && NODE_PATH=$PWD/node_modules npx esbuild ../src/scene.js --bundle --minify --format=iife --outfile=../public/scene.js --log-level=error
