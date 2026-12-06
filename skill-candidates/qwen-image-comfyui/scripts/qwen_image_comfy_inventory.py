#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, time, urllib.request
from pathlib import Path

MODEL_ROOT = Path('/mnt/g/AI/ComfyUI/models')
MANIFEST = Path('<wsl-repo-root>/_third_party_media_reference/qwen_image_comfy_model_manifest.json')
DEFAULT_URLS = ['http://127.0.0.1:8000','http://127.0.0.1:8188']
SETS = {
    'edit-2511': [
        ('diffusion_models','qwen_image_edit_2511_bf16.safetensors'),
        ('text_encoders','qwen_2.5_vl_7b_fp8_scaled.safetensors'),
        ('vae','qwen_image_vae.safetensors'),
    ],
    't2i-2512': [
        ('diffusion_models','qwen_image_2512_fp8_e4m3fn.safetensors'),
        ('text_encoders','qwen_2.5_vl_7b_fp8_scaled.safetensors'),
        ('vae','qwen_image_vae.safetensors'),
        ('loras','Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors'),
    ],
}

def probe(url: str, path: str = '/system_stats', timeout: float = 5.0):
    target = url.rstrip('/') + path
    try:
        with urllib.request.urlopen(target, timeout=timeout) as r:
            raw = r.read(2048)
            return {'url': target, 'ok': True, 'status': r.status, 'sample': raw.decode('utf-8','replace')[:1000]}
    except Exception as e:
        return {'url': target, 'ok': False, 'error': repr(e)}

def file_row(sub: str, name: str):
    p = MODEL_ROOT / sub / name
    return {
        'subfolder': sub,
        'name': name,
        'path_wsl': str(p),
        'path_windows': 'G:\\AI\\ComfyUI\\models\\' + sub.replace('/','\\') + '\\' + name,
        'present': p.exists(),
        'size_bytes': p.stat().st_size if p.exists() else None,
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--json-out')
    ap.add_argument('--set', action='append', dest='sets', choices=sorted(SETS), help='Model set to check; can be repeated.')
    ap.add_argument('--comfy-url', action='append', default=[])
    args=ap.parse_args()
    chosen=args.sets or sorted(SETS)
    rows=[]
    seen=set()
    for s in chosen:
        for sub,name in SETS[s]:
            key=(sub,name)
            if key in seen: continue
            seen.add(key)
            row=file_row(sub,name); row['required_by']=[x for x in chosen if (sub,name) in SETS[x]]; rows.append(row)
    manifest_summary=None
    if MANIFEST.exists():
        data=json.loads(MANIFEST.read_text(errors='replace'))
        manifest_summary={k:data.get(k) for k in ['workflow_count','required_model_count','missing_model_count','present_model_count','created_at']}
    urls=args.comfy_url or DEFAULT_URLS
    out={
        'ok': True,
        'checked_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'model_root_wsl': str(MODEL_ROOT),
        'model_root_windows': 'G:\\AI\\ComfyUI\\models',
        'sets_checked': chosen,
        'required_files': rows,
        'missing_files': [r for r in rows if not r['present']],
        'present_files': [r for r in rows if r['present']],
        'manifest_summary': manifest_summary,
        'comfy_probes': [probe(u) for u in urls],
    }
    out['ready_for_generation'] = not out['missing_files'] and any(p['ok'] for p in out['comfy_probes'])
    text=json.dumps(out, indent=2)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(text, encoding='utf-8')
    print(text)
if __name__=='__main__': main()
