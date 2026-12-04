import sys; from PIL import Image, ImageDraw
out=sys.argv[1]; fs=sys.argv[2:]
ims=[Image.open(f).resize((405,720)) for f in fs]
W=Image.new('RGB',(410*len(ims),740),(20,20,20))
for i,(im,f) in enumerate(zip(ims,fs)):
    W.paste(im,(i*410,20)); ImageDraw.Draw(W).text((i*410+4,4),f.split('/')[-1],fill='yellow')
W.save(out)
