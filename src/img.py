from PIL import Image
P='/tmp/claude-tool-results/b3d273a6-feba-5446-9634-d3db836eb0ab/mcp-claude-in-chrome-blob-1798655'
for n,f in dict(hill='250815-r6sn8y-0136567b',field='250816-edqdrr-5ecfc10d',snow='349667-hqlq16-4647b35b',city='349668-4lf7gr-562077ae',school='448032-lzm32q-ef537a15',desk='558971-qo7vpj-29fb0a9a',ghat='558972-lf88eq-7fa40185').items():
    im=Image.open(P+f+'.png').convert('RGB')
    im.save(f'public/img/{n}-1344.webp',quality=80,method=6);im.resize((768,432),1).save(f'public/img/{n}-768.webp',quality=78,method=6);print(n,im.size)
