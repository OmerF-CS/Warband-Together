# -*- coding: utf-8 -*-
"""Writes Sounds/coop_clap.ogg: four seconds of one person clapping, in time with the animation of make_social_animations.py.
Own work: every clap is a short burst of filtered noise. Needs Python 3, numpy and ffmpeg.
usage: python tools/make_clap_sound.py [output.ogg]"""
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE, LENGTH, FIRST, STEP = 44100, 4.0, .2, .4 # the hands meet at .2, .6, 1.0 ... seconds


def clap(rng):
    n = int(RATE*.16); t = np.arange(n)/RATE
    noise = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1/RATE)
    middle, body = rng.uniform(1050, 1450), rng.uniform(420, 560) # the palms, and the air between them
    shape = np.exp(-(np.log(np.maximum(f, 1)/middle)/.55)**2)+.5*np.exp(-(np.log(np.maximum(f, 1)/body)/.3)**2)+.12*np.exp(-(np.log(np.maximum(f, 1)/4200)/.5)**2)
    sound = np.fft.irfft(noise*shape, n)
    sound *= np.minimum(t/.0012, 1)*(np.exp(-t/.011)+.10*np.exp(-t/.045))
    return sound/np.abs(sound).max()*rng.uniform(.72, 1)


def main(target):
    rng, out = np.random.default_rng(46), np.zeros(int(RATE*LENGTH))
    at = FIRST
    while at < LENGTH-.2:
        one, start = clap(rng), int(RATE*(at+rng.uniform(-.008, .008)))
        out[start:start+len(one)] += one; at += STEP
    target.parent.mkdir(parents=True, exist_ok=True)
    pcm = (out/np.abs(out).max()*.8*32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact',
                    '-flags:a', '+bitexact', '-c:a', 'libvorbis', '-q:a', '4', str(target)], input=pcm, check=True)
    print(target, target.stat().st_size, 'bytes')


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'module_files/Sounds/coop_clap.ogg')
