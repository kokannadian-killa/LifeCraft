"""Walk replay check: walks ~60 m north-east from Lee Ridge at 1.4 m/s and verifies the player follows."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import GeoGame, serve, SPOTS, meters
s = SPOTS['lee_ridge']; end = {'lat': s['lat'] + 0.0004, 'lng': s['lng'] + 0.0004}
with serve() as port, GeoGame(port, s['lat'], s['lng']) as g:
    g.boot(); g.wait_data()
    fixes = g.walk([s, end]); g.page.wait_for_timeout(1500)
    pos = g.stand(); err = meters(pos, end)
    print(f'{len(fixes)} fixes, final error {err:.1f} m, errors={g.errors[:1]}')
    sys.exit(0 if err < 5 else 1)
