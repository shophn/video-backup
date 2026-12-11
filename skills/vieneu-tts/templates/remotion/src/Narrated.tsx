import React from 'react';
import {AbsoluteFill, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Audio} from '@remotion/media';

type Seg = {i: number; from: number; durationInFrames: number; text: string; voice: string};
export type NarratedProps = {timeline: null | {audio: string; segments: Seg[]}};

const Caption: React.FC<{text: string; voice: string; dur: number}> = ({text, voice, dur}) => {
  const f = useCurrentFrame();
  const {width} = useVideoConfig();
  const op = interpolate(f, [0, 6, dur - 6, dur], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: '12%'}}>
      <div style={{opacity: op, maxWidth: width * 0.84, textAlign: 'center', fontFamily: 'Noto Sans, Arial, sans-serif',
        fontSize: width * 0.034, lineHeight: 1.3, color: 'white', background: 'rgba(0,0,0,0.55)', padding: '0.4em 0.8em', borderRadius: 12}}>
        <div style={{fontSize: '0.55em', opacity: 0.7}}>{voice}</div>{text}
      </div>
    </AbsoluteFill>
  );
};

export const Narrated: React.FC<NarratedProps> = ({timeline}) => {
  const f = useCurrentFrame();
  if (!timeline) return null;
  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, hsl(${205 + f * 0.05}, 80%, 55%), hsl(${25 + f * 0.02}, 90%, 60%))`}}>
      <Audio src={staticFile(timeline.audio)} />
      {timeline.segments.map((s) => (
        <Sequence key={s.i} from={s.from} durationInFrames={s.durationInFrames}>
          <Caption text={s.text} voice={s.voice} dur={s.durationInFrames} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
