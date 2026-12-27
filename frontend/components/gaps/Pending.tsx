import { Pressable, Text, View } from 'react-native';

import type { ApiError } from '@/lib/api';
import { styles, wrap } from './styles';

/** What a screen shows until its data has arrived. */
export function Pending({ error, retry }: { error?: ApiError; retry: () => void }) {
  if (!error) {
    return (
      <Text role="status" style={styles.body}>
        Loading…
      </Text>
    );
  }
  return (
    <View role="alert" style={styles.section}>
      <Text role="heading" aria-level={2} style={styles.h2}>
        {error.status === null ? 'The Eyes API could not be reached' : 'The Eyes API returned an error'}
      </Text>
      <Text style={[styles.body, wrap]}>
        {error.status !== null && `HTTP status ${error.status}. `}URL tried: {error.url}
      </Text>
      <Pressable role="button" onPress={retry} style={styles.button}>
        <Text style={styles.buttonText}>Try again</Text>
      </Pressable>
    </View>
  );
}
