import bpy,sys,os,math
bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.mpfb")
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def make(name,gender,skin,hair,clothes,x,age=.5,weight=.5,muscle=.55,height=.5,extra=(),brow="eyebrow001"):
    h=HumanService._create_default_human_info_dict()
    p=h["phenotype"];p["gender"]=gender;p["age"]=age;p["weight"]=weight;p["muscle"]=muscle;p["height"]=height
    p["race"]={"asian":0.25,"caucasian":0.55,"african":0.2}
    h.update(name=name,rig="game_engine",eyes="high-poly/high-poly.mhclo",eyebrows=f"{brow}/{brow}.mhclo",eyelashes="eyelashes02/eyelashes02.mhclo",hair=f"{hair}/{hair}.mhclo",
      clothes=[f"{c}/{c}.mhclo" for c in clothes]+list(extra),skin_mhmat=skin,skin_material_type="GAMEENGINE",eyes_material_type="MAKESKIN",teeth="teeth_base/teeth_base.mhclo")
    s=HumanService.get_default_deserialization_settings();s["subdiv_levels"]=0
    b=HumanService.deserialize_from_dict(h,s)
    r=b.parent or b;r.location.x=x
    for o in [r]+list(r.children_recursive): print(name,o.name,o.type,len(o.data.vertices) if o.type=='MESH' else '',[m.name for m in o.data.materials] if o.type=='MESH' else '')
    return r
make("a",1,"young_asian_male/young_asian_male.mhmat","short04",["male_casualsuit03","shoes03"],-1.5,weight=.55)
make("b",1,"toigo_light_skin_male_bronze/toigo_light_skin_male_bronze.mhmat","short01",["male_casualsuit06","shoes05"],-.5)
make("c",0,"cutoff3d_indian_female_enhanced/cutoff3d_indian_female_enhanced.mhmat","long01",["toigo_fisherman_sweater","toigo_wool_pants","shoes04"],.5)
make("d",0,"young_asian_female/young_asian_female.mhmat","bob01",["female_elegantsuit01","shoes01"],1.5)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='GPU'
pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
for d in pr.devices:d.use=d.type=='OPTIX'
sc.cycles.samples=48;sc.cycles.use_denoising=True
w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.45,.4,1)
l=bpy.data.lights.new("k",'AREA');l.energy=250;l.size=2;lo=bpy.data.objects.new("k",l);lo.location=(2,-3,3);lo.rotation_euler=(.8,0,.5);sc.collection.objects.link(lo)
def cam(loc,tgt,f,out,w,h):
    from mathutils import Vector
    c=bpy.data.cameras.new("c");c.lens=f;o=bpy.data.objects.new("c",c);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o);sc.camera=o
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=out;bpy.ops.render.render(write_still=True)
S=sys.argv[-1]
cam((0,-6,1.2),(0,0,.9),50,S+"/h1.png",1400,700)
for i,x in enumerate((-1.5,-.5,.5,1.5)):cam((x,-1.2,1.65),(x,0,1.55),85,S+f"/h2{i}.png",500,600)
bpy.ops.wm.save_as_mainfile(filepath=S+"/humans_test.blend")
