"""Render only the additional catalog entries using the separate motion-v2 checkout."""
import os, sys, json, subprocess, argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = Path(os.environ["V2"]).resolve()
ART = Path(os.environ["ART"]).resolve()
DATA = Path(os.environ["HANDOFF"]).resolve()
BODY = ART / "body-v3-v3"
CATALOG = HERE.parents[2] / "android/src/main/assets/catalog.js"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE),str(V2),str(V2.parent/"motion-v1"),str(V2.parent/"body-v3")]
TEMPLATES = {
    "floor-seated-underhand-single-arm-pulldown":"single-arm-lat-pulldown",
    "decline-russian-twist":"dumbbell-russian-twist",
    "decline-otis-up":"dumbbell-situp",
    "hammer-strength-v-squat":"pendulum-squat-v-squat",
    "machine-face-pulls":"machine-face-pulls",
    "bodyweight-russian-twist":"dumbbell-russian-twist",
    "decline-crunch":"decline-crunch",
    "ex_0007":"single-arm-lat-pulldown",
    "ex_0641":"dumbbell-situp",
    "crunches":"dumbbell-situp",
}

def new_exercise(key):
    from inputs import Handoff
    handoff=Handoff(DATA)
    ex=handoff.exercise(TEMPLATES[key])
    catalog=json.loads(CATALOG.read_text(encoding="utf8").split("window.EXERCISE_LIST=",1)[1].split(";\n",1)[0])
    row=next(r for r in catalog if r["k"]==key)
    ex.key,ex.name,ex.steps=key,row["n"],row["s"]
    ex.weights=dict(row["m"])
    p=ex.params
    if key=="floor-seated-underhand-single-arm-pulldown":
        ex.scene="坐地单臂高位下拉"
        ex.weights={"lats":1,"biceps":.5,"forearm":.5}
        p.update(grip="neutral",support_grip="thumb_down",support="floor_mat",machine_layout="cable_station",arm_path="diagonal")
    elif key in ("decline-otis-up","decline-russian-twist","decline-crunch","bodyweight-russian-twist"):
        ex.asset_group="small_props"
        p.update(equipment="plate",grip="neutral")
        if key=="bodyweight-russian-twist":
            ex.scene="坐地持片"
            p.update(support="floor_mat")
        else:
            ex.scene="下斜凳持片"
            p.update(support="bench_back",bench_angle_deg=-18,bench_incline="decline")
        if key=="decline-otis-up":
            ex.weights={"abs":1,"obliques":.5,"deltoid-anterior":.5}
        elif key!="decline-crunch":
            ex.weights={"obliques":1,"abs":.5}
    elif key=="machine-face-pulls":
        ex.weights={"deltoid-posterior":1,"trapezius":.5,"rhomboids":.5}
    elif key=="ex_0007":
        p.update(limb_mode="alternating")
        ex.weights={"lats":1,"forearm":.5,"biceps":.5}
        ex.unilateral=False
    elif key=="ex_0641":
        ex.weights={"abs":1,"obliques":.5,"deltoid-anterior":.5}
    if key in ("ex_0641","crunches"):
        ex.asset_group="small_props"
        ex.motion="仰卧起坐" if key=="ex_0641" else "卷腹"
        ex.scene="仰卧持片"
        p.update(equipment="plate",grip="neutral",core_variant="sit_up" if key=="ex_0641" else "spinal_flexion")
    return ex

def inside():
    import run_blender
    key=sys.argv[sys.argv.index("--key")+1]
    ex=new_exercise(key)
    from types import SimpleNamespace
    run_blender.Handoff=lambda _:SimpleNamespace(exercise=lambda k:ex)
    from profiles import install
    install(key)
    run_blender.main()

def run(key,args):
    from build import encode
    dest=ART/"personal-six"/args.tag
    d=dest/key
    d.mkdir(exist_ok=True,parents=True)
    cmd=[os.environ["BLENDER"],"-b","-t","2","--factory-startup","--python-exit-code","1","--python",str(Path(__file__).resolve()),"--","--key",key,"--data",str(DATA),"--body",str(BODY),"--out",str(dest)]
    if args.check: cmd.append("--check-only")
    if args.proof: cmd.append("--proof-only")
    with (dest/(key+".log")).open("w",encoding="utf8") as log:
        status=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT).returncode
    if status:
        print(key,"failed; inspect",log.name,flush=True)
        return False
    if not args.check and not args.proof:
        encode(d,key)
    print(key,"OK",flush=True)
    return True

if __name__=="__main__":
    if "--" in sys.argv:
        inside()
    else:
        from concurrent.futures import ThreadPoolExecutor
        cli=argparse.ArgumentParser()
        cli.add_argument("keys",choices=list(TEMPLATES),nargs="+")
        cli.add_argument("--tag",default="render",choices=None)
        cli.add_argument("--check",action="store_true")
        cli.add_argument("--proof",action="store_true")
        args=cli.parse_args()
        if not args.tag.replace("-","").isalnum() or args.tag.lower()=="outputs":
            cli.error("expected a single render folder distinct from outputs")
        if len(set(args.keys))!=len(args.keys):
            cli.error("duplicate keys would share a render folder")
        with ThreadPoolExecutor(max_workers=3) as pool:
            passed=list(pool.map(lambda k:run(k,args),args.keys))
        sys.exit(0 if all(passed) else 1)
