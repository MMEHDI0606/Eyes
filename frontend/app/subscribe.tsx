import { useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { Page } from '@/components/gaps/Page';
import { column, styles } from '@/components/gaps/styles';
import { color, Fonts, Layout } from '@/constants/theme';
import { post } from '@/lib/api';
import { useHydrated } from '@/lib/hydrated';

const SECTIONS = [
  [
    'Censored news',
    'Reporting from outlets that a government has blocked or outlawed, and topics many people are posting about that no outlet Eyes checks has covered.',
  ],
  ['Tech updates', 'What changed in technology, from the outlets that cover it every day.'],
  ['World', 'The stories of the day from five international newsrooms.'],
  ['Business and economy', 'Markets, companies and the cost of living.'],
];

export default function SubscribeScreen() {
  // The exported HTML has no query string, so a link's token is only read after hydration.
  const hydrated = useHydrated();
  const params = useLocalSearchParams<{ confirm?: string; unsubscribe?: string }>();
  const confirm = hydrated ? params.confirm : undefined;
  const unsubscribe = hydrated ? params.unsubscribe : undefined;

  return (
    <Page title="Newsletter">
      <View style={styles.stack}>
        <Text role="heading" aria-level={1} style={styles.h1}>
          The daily issue
        </Text>
        <Text style={styles.lede}>
          One email a day with twenty stories in four sections, chosen from what Eyes collects and
          from newsrooms around the world.
        </Text>
      </View>
      {confirm ? <Confirm token={confirm} /> : unsubscribe ? <Unsubscribe token={unsubscribe} /> : <SignUp />}
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          In every issue
        </Text>
        <View role="list">
          {SECTIONS.map(([name, text], i) => (
            <View role="listitem" key={name} style={[styles.item, local.section]}>
              <Text style={[styles.data, local.number]}>0{i + 1}</Text>
              <View style={local.sectionText}>
                <Text style={styles.h3}>{name}</Text>
                <Text style={[styles.body, column]}>{text}</Text>
              </View>
            </View>
          ))}
        </View>
        <Text style={[styles.small, column]}>
          Five stories in each. Headlines are the publishers’ own, and every issue links to where it
          came from. A topic can lack coverage for many reasons; Eyes does not claim to know which.
        </Text>
      </View>
    </Page>
  );
}

function SignUp() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<number | null | 'sending'>();

  const send = async () => {
    setStatus('sending');
    setStatus(await post('/api/subscribe', { email }));
  };

  if (status === 202) {
    return (
      <Text role="status" style={[styles.lede, local.answer]}>
        Check your inbox. The link in the email confirms your address, and nothing is sent until you
        press it.
      </Text>
    );
  }
  return (
    <View style={styles.stack}>
      <Text nativeID="email-label" style={styles.small}>
        Email address
      </Text>
      <View style={local.form}>
        <TextInput
          aria-labelledby="email-label"
          value={email}
          onChangeText={setEmail}
          onSubmitEditing={send}
          inputMode="email"
          autoComplete="email"
          autoCapitalize="none"
          placeholder="you@example.com"
          placeholderTextColor={color.tertiary}
          style={local.input}
        />
        <Pressable role="button" disabled={status === 'sending'} onPress={send} style={styles.primaryButton}>
          <Text style={styles.primaryButtonText}>Subscribe</Text>
        </Pressable>
      </View>
      {status !== undefined && status !== 'sending' && (
        <Text role="alert" style={styles.body}>
          {status === 422
            ? 'That does not look like an email address.'
            : status === 429
              ? 'Too many people signed up today. Try again tomorrow.'
              : 'The sign-up could not be sent. Try again in a moment.'}
        </Text>
      )}
      <Text style={[styles.small, column]}>
        Your address is used only to send you the issue. Every issue has a link that unsubscribes you
        at once.
      </Text>
    </View>
  );
}

function Confirm({ token }: { token: string }) {
  const [status, setStatus] = useState<number | null>();
  useEffect(() => {
    let current = true;
    post(`/api/subscribe/confirm?token=${encodeURIComponent(token)}`).then((s) => current && setStatus(s));
    return () => {
      current = false;
    };
  }, [token]);

  if (status === undefined) {
    return (
      <Text role="status" style={styles.body}>
        Loading…
      </Text>
    );
  }
  return (
    <Text role={status === 204 ? 'status' : 'alert'} style={[styles.lede, local.answer]}>
      {status === 204
        ? 'You are subscribed. The next issue comes to your inbox within a day.'
        : status === 404
          ? 'This link is no longer valid. Enter your address again on the newsletter page.'
          : 'Your address could not be confirmed just now. Open the link again in a moment.'}
    </Text>
  );
}

function Unsubscribe({ token }: { token: string }) {
  const [status, setStatus] = useState<number | null>();
  if (status === 204) {
    return (
      <Text role="status" style={[styles.lede, local.answer]}>
        You are unsubscribed. No more issues will come to this address.
      </Text>
    );
  }
  return (
    <View style={styles.stack}>
      <Text style={styles.body}>Stop the daily issue for this address?</Text>
      <Pressable
        role="button"
        onPress={async () => setStatus(await post(`/api/unsubscribe?token=${encodeURIComponent(token)}`))}
        style={styles.primaryButton}>
        <Text style={styles.primaryButtonText}>Unsubscribe</Text>
      </Pressable>
      {status !== undefined && (
        <Text role="alert" style={styles.body}>
          That did not go through. Try again in a moment.
        </Text>
      )}
    </View>
  );
}

const local = StyleSheet.create({
  answer: { color: color.text },
  form: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  input: {
    flexGrow: 1,
    flexBasis: 260,
    maxWidth: 420,
    paddingHorizontal: Layout.spacing.md,
    paddingVertical: 12,
    color: color.text,
    fontFamily: Fonts?.sans,
    fontSize: 17,
    lineHeight: 22,
    backgroundColor: color.raised,
    borderWidth: 1,
    borderColor: color.lineStrong,
    borderRadius: 2,
  },
  section: { flexDirection: 'row', columnGap: Layout.spacing.lg },
  number: { paddingTop: 4 },
  sectionText: { flexShrink: 1, gap: Layout.spacing.sm },
});
