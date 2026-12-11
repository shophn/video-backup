#!/bin/bash
# sfx_synth.sh <out_dir>: a small sound-effect kit synthesised with FFmpeg (no samples, so no licence question):
# bell (temple bell), chime, page (page turn), brush (brush/pen stroke), whoosh (transition), pop (UI pop),
# thud (soft impact). 48 kHz stereo WAV, peak about -3 dBFS. Idempotent.
set -euo pipefail
O=$1; mkdir -p "$O"
mk() { [ -f "$O/$1.wav" ] || ffmpeg -v error -y -filter_complex "$2,aformat=sample_rates=48000:channel_layouts=stereo,loudnorm=I=-20:TP=-3" -ar 48000 "$O/$1.wav"; }
mk bell   "aevalsrc='0.45*sin(2*PI*196*t)*exp(-0.8*t)+0.3*sin(2*PI*392.6*t)*exp(-1.1*t)+0.22*sin(2*PI*589*t)*exp(-1.5*t)+0.15*sin(2*PI*787*t)*exp(-2.1*t)+0.08*sin(2*PI*1185*t)*exp(-3*t)':d=5:s=48000,afade=t=in:d=0.004"
mk chime  "aevalsrc='0.4*sin(2*PI*1046.5*t)*exp(-2.2*t)+0.3*sin(2*PI*1568*t)*exp(-2.8*t)+0.2*sin(2*PI*2093*t)*exp(-3.5*t)':d=2.5:s=48000,afade=t=in:d=0.003"
mk page   "anoisesrc=d=0.45:c=pink:a=0.6:s=48000,highpass=f=900,lowpass=f=7000,volume='0.3+0.7*sin(PI*t/0.45)':eval=frame,afade=t=in:d=0.04,afade=t=out:st=0.2:d=0.25"
mk brush  "anoisesrc=d=0.7:c=brown:a=0.7:s=48000,bandpass=f=2500:w=1800,afade=t=in:d=0.12,afade=t=out:st=0.35:d=0.35"
mk whoosh "anoisesrc=d=0.8:c=pink:a=0.7:s=48000,bandpass=f=1200:w=900,afade=t=in:d=0.35:curve=exp,afade=t=out:st=0.4:d=0.4:curve=exp"
mk pop    "aevalsrc='0.6*sin(2*PI*(520+900*exp(-30*t))*t)*exp(-18*t)':d=0.35:s=48000"
mk thud   "aevalsrc='0.8*sin(2*PI*(55+80*exp(-25*t))*t)*exp(-9*t)':d=0.6:s=48000,lowpass=f=400"
ls "$O"
