import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
import sys, subprocess, numpy as np, multiprocessing as mp, time
import cv2; cv2.setNumThreads(1)
import film, timeline as TL
assert abs(len(np.load(os.path.join(film.HERE, '..', 'audio', 'vo', 'env.npy'))) - TL.NF) < 45, 'stale env.npy: run timeline.py'
def chunk(args):
    i, f0, f1, out, step = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(30 / step), '-i', '-',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', os.environ.get('CRF', '16'), '-g', '240', '-bf', '0', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-f', 'h264', out], stdin=subprocess.PIPE)
    for f in range(f0, f1, step): p.stdin.write(np.ascontiguousarray(film.frame(f / 30)).tobytes())
    p.stdin.close(); p.wait(); return out
if __name__ == '__main__':
    out = sys.argv[1]; t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0; t1 = float(sys.argv[3]) if len(sys.argv) > 3 else TL.DUR
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    f0, f1 = int(t0 * 30), int(t1 * 30); n = 20; os.makedirs('/home/pmli/workspace/claude-showroom/byyou/out/chunks', exist_ok=True)
    edges = np.linspace(f0, f1, n + 1).astype(int); edges = f0 + (edges - f0) // step * step; edges[-1] = f1
    jobs = [(i, edges[i], edges[i + 1], f'/home/pmli/workspace/claude-showroom/byyou/out/chunks/{os.path.basename(out)}_{i:02d}.h264', step) for i in range(n) if edges[i + 1] > edges[i]]
    st = time.time()
    with mp.Pool(10) as pool: outs = pool.map(chunk, jobs, chunksize=1)
    raw = out + '.h264'
    with open(raw, 'wb') as fo:
        for o in outs: fo.write(open(o, 'rb').read())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(30 // step), '-i', raw, '-c', 'copy', out], check=True)
    os.remove(raw)
    print('rendered', out, f1 - f0, 'frames in', round(time.time() - st), 's')
