"""e2e_guard wrapper: throttled (Pixel 7, 4x CPU, Fast 4G) then unthrottled cold/warm load of $LC_URL. Output in qa-shots/dev3-dec5/."""
import os, subprocess, sys
U = os.environ['LC_URL']; D = 'qa-shots/dev3-dec5'; H = os.path.dirname(os.path.abspath(__file__))
rc = 0
for tag, flag in (('throttled', ['--throttle']), ('plain', [])):
    rc |= subprocess.call([sys.executable, H + '/load_dev3.py', U, *flag, '--out', f'{D}/load-{tag}.json', '--shots', f'{D}/load-{tag}-shots'], timeout=1500)
sys.exit(rc)
