#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, time, urllib.request, urllib.error
from pathlib import Path

MODEL_ROOT = Path('/mnt/g/AI/ComfyUI/models')
MODELS = {
  'edit-2511': [
    {'subfolder':'diffusion_models','name':'qwen_image_edit_2511_bf16.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI/resolve/main/split_files/diffusion_models/qwen_image_edit_2511_bf16.safetensors'},
    {'subfolder':'text_encoders','name':'qwen_2.5_vl_7b_fp8_scaled.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors'},
    {'subfolder':'vae','name':'qwen_image_vae.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors'},
  ],
  't2i-2512': [
    {'subfolder':'diffusion_models','name':'qwen_image_2512_fp8_e4m3fn.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/diffusion_models/qwen_image_2512_fp8_e4m3fn.safetensors'},
    {'subfolder':'text_encoders','name':'qwen_2.5_vl_7b_fp8_scaled.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors'},
    {'subfolder':'vae','name':'qwen_image_vae.safetensors','url':'https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors'},
    {'subfolder':'loras','name':'Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors','url':'https://huggingface.co/lightx2v/Qwen-Image-2512-Lightning/resolve/main/Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors'},
  ],
}

def target(m):
    return MODEL_ROOT / m['subfolder'] / m['name']

def head_size(url: str, timeout=30):
    req=urllib.request.Request(url, method='HEAD', headers={'User-Agent':'STARFRAME-Qwen-ComfyUI/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {'ok': True, 'status': r.status, 'content_length': int(r.headers.get('content-length') or 0), 'etag': r.headers.get('etag')}
    except Exception as e:
        return {'ok': False, 'error': repr(e), 'content_length': None}

def download_one(m, dry=False, force=False):
    p=target(m); p.parent.mkdir(parents=True, exist_ok=True)
    info=head_size(m['url'])
    final_size=p.stat().st_size if p.exists() else 0
    row={'name':m['name'],'url':m['url'],'target_wsl':str(p),'target_windows':'G:\\AI\\ComfyUI\\models\\'+m['subfolder']+'\\'+m['name'],'head':info,'already_present':p.exists(),'existing_size':final_size}
    expected=info.get('content_length') if info.get('ok') else None
    if p.exists() and expected and final_size==expected and not force:
        row['action']='skip_complete'; print(json.dumps(row)); return row
    if dry:
        row['action']='dry_run'; print(json.dumps(row)); return row
    part=p.with_suffix(p.suffix+'.part')
    mode='wb'; start=0
    if part.exists() and not force:
        start=part.stat().st_size
        mode='ab'
    headers={'User-Agent':'STARFRAME-Qwen-ComfyUI/1.0'}
    if start:
        headers['Range']=f'bytes={start}-'
    req=urllib.request.Request(m['url'], headers=headers)
    print(f"DOWNLOAD_START {m['name']} existing_part={start} expected={expected} -> {p}", flush=True)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            if start and getattr(r,'status',None)==200:
                print('SERVER_IGNORED_RANGE restarting_part', flush=True)
                mode='wb'; start=0
            done=start; last=time.monotonic()
            with part.open(mode+'b' if mode in ['w','a'] else mode) as f:
                while True:
                    chunk=r.read(1024*1024*8)
                    if not chunk: break
                    f.write(chunk); done += len(chunk)
                    now=time.monotonic()
                    if now-last>=5:
                        pct=(done/expected*100) if expected else 0
                        print(f"PROGRESS {m['name']} {done} / {expected or '?'} bytes {pct:.2f}%", flush=True)
                        last=now
        part.replace(p)
        row['action']='downloaded'; row['final_size']=p.stat().st_size
        print(json.dumps(row)); return row
    except Exception as e:
        row['action']='failed'; row['error']=repr(e); row['part_size']=part.stat().st_size if part.exists() else 0
        print(json.dumps(row), flush=True)
        raise

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--set', action='append', dest='sets', choices=sorted(MODELS), required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--json-out')
    args=ap.parse_args()
    selected=[]; seen=set()
    for s in args.sets:
        for m in MODELS[s]:
            key=(m['subfolder'],m['name'])
            if key not in seen:
                mm=dict(m); mm['required_by']=[x for x in args.sets if any((n['subfolder'],n['name'])==key for n in MODELS[x])]
                selected.append(mm); seen.add(key)
    results=[]
    for m in selected:
        results.append(download_one(m, dry=args.dry_run, force=args.force))
    out={'ok': all(r.get('action') not in ['failed'] for r in results), 'sets': args.sets, 'dry_run': args.dry_run, 'results': results}
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(out,indent=2), encoding='utf-8')
if __name__=='__main__': main()
