import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, set_restaurant as S, props_ch as C
R=S.REST
q=T.flop_point({'pos':R['milo_seat'],'yaw':R['milo_yaw']},seat_y=R['seat_y'],table_y=R['table_top'],t=0.1)
print('flop head', T.head_center('milo_suit',q), 'hand_r', T.hand_world('milo_suit',q,'r'))
M,_=T.part_matrices('milo_suit',q)['head']; print('head z axis (face dir)', np.round(np.array(M)[:3,2],2))
print('breadsticks', R['breadsticks'])
q=T.carried({'yaw':0},center=(0,3.2,0),t=0.1)
M,_=T.part_matrices('chef',q)['head']; print('carried head',np.round(np.array(M)[:3,3],2),'facedir',np.round(np.array(M)[:3,2],2))
print('hug',np.round(T.hug_frame('chef',q)[:3,3],2))
for k in ('foot_l','leg_l','shin_l'):
    pm=T.part_matrices('chef',q)
    if k in pm: print(k,np.round(np.array(pm[k][0])[:3,3],2))
print(list(T.part_matrices('chef',q).keys()))
q=T.stretcher_recline({'pos':(0,2.2,0),'yaw':0},'milo_suit')
M,_=T.part_matrices('milo_suit',q)['head']; print('stretcher head',np.round(np.array(M)[:3,3],2),'facedir',np.round(np.array(M)[:3,2],2))
pm=T.part_matrices('milo_suit',q); print({k:np.round(np.array(v[0])[:3,3],2) for k,v in pm.items() if 'foot' in k or 'shin' in k})
q=T.carry_side({'yaw':0},t=0.1,style='fed'); print('carry hands',T.hand_world('fed',q,'l'),T.hand_world('fed',q,'r'))
