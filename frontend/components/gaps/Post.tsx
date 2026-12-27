import { useState } from 'react';
import { Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import type { Sample } from '@/lib/api';
import { direction, networkName } from '@/lib/format';
import { column, styles, wrap } from './styles';

export function Post({ sample, time, dense }: { sample: Sample; time: string; dense?: boolean }) {
  const body = [dense ? styles.dense : styles.body, column, wrap];
  const lines = dense ? 8 : undefined;
  return (
    <View role="article" style={dense ? { gap: 8 } : styles.item}>
      <Text style={styles.tag}>Unverified post</Text>
      <Text style={[styles.data, wrap]}>
        {networkName(sample.network)}, {sample.author}, {time}
      </Text>
      <Text
        {...{ lang: sample.lang || undefined, dir: direction(sample.lang) }}
        numberOfLines={lines}
        style={body}>
        {sample.text}
      </Text>
      {sample.text_en && (
        <View>
          <Text style={styles.small}>English translation</Text>
          <Text numberOfLines={lines} style={body}>
            {sample.text_en}
          </Text>
        </View>
      )}
      {sample.media && <Attached key={sample.media} src={sample.media} />}
      <ExternalLink
        href={sample.url as `https://${string}`}
        rel="noopener noreferrer"
        aria-label={`Original post by ${sample.author}, opens in a new tab`}
        style={[dense ? styles.denseLink : styles.link, { alignSelf: 'flex-start' }]}>
        Original post
      </ExternalLink>
    </View>
  );
}

function Attached({ src }: { src: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) return null;
  // A plain img: the React Native image has neither lazy loading nor a referrer policy on the web.
  return (
    <img
      alt="Image attached to the post"
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
      style={{ display: 'block', width: '100%', maxWidth: 480, height: 180, objectFit: 'cover', borderRadius: 2 }}
      src={src}
    />
  );
}
