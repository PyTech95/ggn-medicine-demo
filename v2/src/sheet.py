from PIL import Image
im=[Image.open(f'/tmp/ph/b{i}.png').convert('RGB') for i in (3,4,5)]
o=Image.new('RGB',(1800,1500),'white')
o.paste(im[0].resize((1000,659)),(0,0));o.paste(im[2].resize((1000,562)),(0,680))
o.paste(im[1].crop((0,0,390,1500)),(1020,0));o.paste(im[1].crop((0,1500,390,3000)),(1420,0))
o.save('/tmp/ph/m2.png')
