import sys; sys.path.insert(0,'/home/user/xolefray/twitch')
sys.argv=['x','strips']
exec(open('/home/user/xolefray/twitch/tests/anim_b/review.py').read().split("if sys.argv[1]=='review'")[0])
s=CUE['fx_s04_screech']
sheet([s+0.47,s+0.62,s+0.78,CUE['fx_s04_door'],CUE['tw_11'],CUE['tw_13']+1/30],'/home/user/xolefray/twitch/tests/anim_b/fix_strip.png',0.3,6)
