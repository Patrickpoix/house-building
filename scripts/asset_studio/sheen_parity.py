"""Reconcile one pre-existing Studio GLB with its static Principled sheen. Preserve BIN verbatim."""
from pathlib import Path
import copy
import json
import struct
import sys
import bpy

ROOT=Path.cwd()/"assets"/"Studio"
KEY="KHR_materials_sheen"


def split(data):
    magic,ver,total,n,kind=struct.unpack_from("<4sIIII",data)
    if (magic,ver,total,kind)!=(b"glTF",2,len(data),0x4e4f534a):
        raise ValueError("Expected GLB 2.0 with JSON header")
    return json.loads(data[20:20+n]),data[20+n:]


def candidate(asset,source):
    """Only adjust existing factors when a GLB contains an exact unweighted tint."""
    bpy.ops.wm.open_mainfile(filepath=str(source/(asset+".blend")),load_ui=False,use_scripts=False)
    old,chunk=split((source/(asset+".glb")).read_bytes())
    doc=copy.deepcopy(old)
    revised={}
    for i,m in enumerate(doc["materials"]):
        spec=m.get("extensions",{}).get(KEY)
        if not spec:
            continue
        name=m["name"]
        graph=bpy.data.materials[name].node_tree
        shader=graph.nodes["Principled BSDF"]
        weight,tint=[shader.inputs[p] for p in ("Sheen Weight","Sheen Tint")]
        if tint.is_linked or weight.is_linked or "sheenColorTexture" in spec:
            raise ValueError("Not a static colour: "+name)
        rgb=list(tint.default_value[:3])
        factor=spec.get("sheenColorFactor",[0]*3)
        fixed=[round(c*weight.default_value,7) for c in rgb]
        if all(abs(x-y)<1e-6 for x,y in zip(factor,fixed)):
            continue
        if not all(abs(x-y)<1e-6 for x,y in zip(factor,rgb)):
            raise ValueError("GLB does not match source: "+name)
        spec["sheenColorFactor"]=fixed
        revised[i]=factor
        print("TINT",asset,name,factor,"to",fixed,flush=True)
    if not revised:
        raise ValueError("No unmatched static sheen")
    raw=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode("utf8")
    raw+=b" "*(-len(raw)%4)
    payload=struct.pack("<4sIIII",b"glTF",2,20+len(raw)+len(chunk),len(raw),0x4e4f534a)+raw+chunk
    check,body=split(payload)
    for i,prior in revised.items():
        check["materials"][i]["extensions"][KEY]["sheenColorFactor"]=prior
    if body!=chunk or check!=old:
        raise ValueError("Unexpected geometry or metadata difference")
    return payload


def main(asset,version,next_version,*paired):
    if not (asset.isascii() and asset.replace("-","").isalnum()):
        raise ValueError("Expected Studio name")
    if not all(t.startswith("r") and t[1:].isdigit() for t in (version,next_version)):
        raise ValueError("Expected numbered revisions")
    folder=ROOT/asset.removesuffix("-on")
    if (folder/".gitignore").read_text().strip()!="*":
        raise ValueError("Expected local-only delivery path")
    if paired and paired!=(asset+"-on",):
        raise ValueError("Optional second state must be the matching lit pose")
    results={name:candidate(name,folder/version) for name in (asset,*paired)}
    target=folder/next_version
    target.mkdir(exist_ok=False)
    for name,result in results.items():
        with (target/(name+".glb")).open("xb") as f:
            f.write(result)
        print("DELIVERY",name,next_version,len(result))


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
