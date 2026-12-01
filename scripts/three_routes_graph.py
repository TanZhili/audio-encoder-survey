"""Geometry and styles shared by the inline SVG and the native PPTX roadmap."""
from three_routes_content import NODES,FORKS,PAIRS,SIDE
RED='B50924'; BRAND='C7000A'; INK='22282C'; GRAY='505B62'; LINE='9EA8AE'; BORDER='CCD2D5'; LIGHT='F2F4F5'; WHITE='FFFFFF'; ROSE='FFF3F4'; TEAL='17675E'; TEAL_TINT='F0F7F5'; GOLD='92601B'; GOLD_TINT='FFF6E7'; BLACK='333E45'
# fill, border, title, second line
NODE_PALETTE={'input':(BLACK,BLACK,WHITE,WHITE),'shared':('F5E9EC','C6838D','8D1023','613640'),'trunk':('FCF6F7','CE9AA3','841729',INK),'ckpt':(WHITE,'7D8B91',INK,GRAY),'train':('F5F7F8','BCC6CB',INK,GRAY),'end':('EAF3F1','99BCB4','124C43','2B4B46'),'side':('FFF8EC','CFAC74','795219','614C2E')}

def paths():
    g=[]
    def add(a,b,arrow=False,side=False,frm=None,to=None):g.append((a,b,arrow,side,frm,to))
    for key,bus,children in FORKS:
        _,yc,x,w,*_=NODES[key];ys=[NODES[v][1] for v in children]
        add((x+w,yc),(bus,yc),frm=key)
        ys2=sorted(set(ys+[yc]));
        for a,b in zip(ys2,ys2[1:]):add((bus,a),(bus,b),side=any(NODES[v][1]==b and v in SIDE for v in children) and b>yc)
        for k,y in zip(children,ys):add((bus,y),(NODES[k][2],y),True,k in SIDE,to=k)
    for k,j in PAIRS:
        _,y,x,w,*_=NODES[k]; xx=NODES[j][2]; yy=NODES[j][1];assert y==yy
        add((x+w,y),(xx,yy),True,j in SIDE,k,j)
    return g
