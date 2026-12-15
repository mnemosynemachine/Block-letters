"""Feather the board/rack split so no hairline shows where the two images meet.

Browsers anti-alias each scaled image's edge separately, so a semi-transparent floor shadow
that is cut in two shows a light 1 px line at the cut. Fix: the board image runs PAD rows past
the cut, fading out, while the rack's first PAD rows fade in by the complementary weight (opaque
pixels stay opaque; they are identical in both images). The page draws the board PAD rows taller
than its layout box (registration board.overlap), so the two fades sum back to the original shadow
and both image edges fall where the alpha is near zero.
"""
import numpy as np
from PIL import Image

PAD = 12   # long enough that a sub-pixel misplacement of either image (browsers snap layers) stays invisible

def feather(board_im, rack_im, pad=PAD):
    b = np.asarray(board_im.convert('RGBA')).astype(np.float32)
    r = np.asarray(rack_im.convert('RGBA')).astype(np.float32)
    assert b.shape[1] == r.shape[1], 'board and rack must share x range'
    w = 1.0 - (np.arange(pad, dtype=np.float32) + 0.5) / pad            # board weight per overlap row
    ext = r[:pad].copy(); ext[..., 3] *= w[:, None]
    opaque = r[:pad, :, 3] >= 254.5
    r2 = r.copy(); a = r[:pad, :, 3] / 255.0; bw = a * w[:, None]                      # board's alpha in the overlap
    # the rack is drawn over the board: pick its alpha so rack-over-board equals the original alpha exactly
    r2[:pad, :, 3] = np.where(opaque, r[:pad, :, 3], 255.0 * (a - bw) / np.maximum(1e-6, 1 - bw))
    nb = np.concatenate([b, ext], 0)
    return (Image.fromarray(np.clip(nb + .5, 0, 255).astype('uint8'), 'RGBA'),
            Image.fromarray(np.clip(r2 + .5, 0, 255).astype('uint8'), 'RGBA'), pad)
