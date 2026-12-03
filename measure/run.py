import pycolmap,os,glob,numpy as np
if os.path.exists("db.db"):os.remove("db.db")
for d in sorted(os.listdir("images")):
    names=[f"{d}/{n}" for n in sorted(os.listdir("images/"+d))]
    from PIL import Image
    w,h=Image.open("images/"+names[0]).size
    diag=np.hypot(w,h)
    f=float(d.split('_')[0][1:])/43.27*diag if d[0]=='p' else 26/43.27*diag*1.1
    r=pycolmap.ImageReaderOptions(camera_model="SIMPLE_RADIAL",camera_params=f"{f},{w/2},{h/2},0")
    eo=pycolmap.FeatureExtractionOptions();eo.max_image_size=2000;eo.num_threads=12
    eo.sift.max_num_features=6000;eo.sift.peak_threshold=0.004
    pycolmap.extract_features("db.db","images",image_names=names,camera_mode=pycolmap.CameraMode.PER_FOLDER,reader_options=r,extraction_options=eo)
print("extracted",flush=True)
pycolmap.match_exhaustive("db.db")
print("matched",flush=True)
os.makedirs("out",exist_ok=True)
o=pycolmap.IncrementalPipelineOptions();o.min_model_size=8
m=pycolmap.incremental_mapping("db.db","images","out",options=o)
for k,v in m.items():print(k,v.summary());print(sorted(i.name for i in v.images.values()if i.has_pose and i.name[0]=='p'))
