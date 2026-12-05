"""e2e_guard wrapper: intro check, then health, spawns, sound probes on $LC_URL. Output in qa-shots/dev3-dec5/probes/."""
import os, subprocess, sys
U = os.environ['LC_URL']; D = 'qa-shots/dev3-dec5/probes'; H = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True)
rc = subprocess.call([sys.executable, H + '/intro_check.py', U, f'{D}/intro.json', D], timeout=900)
for part in ('health', 'spawns', 'spawns2', 'sound'):
    rc |= subprocess.call([sys.executable, H + '/probe_dev3.py', U, '--part', part, '--out', f'{D}/{part}.json', '--shots', D], timeout=1200, stdout=subprocess.DEVNULL)
    print('probe', part, 'done', flush=True)
sys.exit(rc)
