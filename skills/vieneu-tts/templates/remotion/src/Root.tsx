import React from 'react';
import {Composition, staticFile} from 'remotion';
import {Narrated, type NarratedProps} from './Narrated';

// remotion.json is written by vntts.py narrate: {fps, durationInFrames, audio, segments:[{from, durationInFrames, text, voice}]}
const calculateMetadata = async ({props}: {props: NarratedProps}) => {
  const tl = await fetch(staticFile('remotion.json')).then((r) => r.json());
  return {durationInFrames: tl.durationInFrames, fps: tl.fps, props: {...props, timeline: tl}};
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="narrated-16x9" component={Narrated} width={1920} height={1080} fps={30} durationInFrames={1}
      defaultProps={{timeline: null}} calculateMetadata={calculateMetadata} />
    <Composition id="narrated-9x16" component={Narrated} width={1080} height={1920} fps={30} durationInFrames={1}
      defaultProps={{timeline: null}} calculateMetadata={calculateMetadata} />
  </>
);
