import { Link, usePathname } from 'expo-router';
import Head from 'expo-router/head';
import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { color, Layout } from '@/constants/theme';
import { styles } from './styles';

const NAV = [
  { href: '/', label: 'Live' },
  { href: '/gaps', label: 'Gaps' },
  { href: '/archive', label: 'Archive' },
  { href: '/method', label: 'Method' },
] as const;

export function Page({ title, wide, children }: { title: string; wide?: boolean; children: ReactNode }) {
  const pathname = usePathname();
  return (
    <ScrollView style={local.scroll} contentContainerStyle={[local.content, wide && local.wide]}>
      <Head>
        <title>{`${title} | Eyes`}</title>
      </Head>
      <View role="banner" style={local.header}>
        <Text style={styles.h3}>Eyes</Text>
        <View role="navigation" aria-label="Main" style={local.nav}>
          {NAV.map(({ href, label }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                style={[local.navLink, active && local.navLinkActive]}
                {...(active && { 'aria-current': 'page' })}>
                {label}
              </Link>
            );
          })}
        </View>
      </View>
      <View role="main" style={local.main}>
        {children}
      </View>
      <View role="contentinfo" style={local.footer}>
        <Text style={styles.small}>
          Eyes lists topics that rose on open social networks while few publishers covered them. It
          makes no claim about why coverage is missing, or about whether any post is accurate.
        </Text>
      </View>
    </ScrollView>
  );
}

const local = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: color.background },
  content: {
    width: '100%',
    maxWidth: 1200,
    alignSelf: 'center',
    paddingHorizontal: Layout.spacing.md,
    paddingBottom: Layout.spacing.xl,
  },
  wide: { maxWidth: 1920 },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: Layout.spacing.lg,
    paddingVertical: Layout.spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: color.line,
  },
  nav: { flexDirection: 'row', gap: Layout.spacing.md },
  navLink: {
    ...StyleSheet.flatten(styles.body),
    paddingVertical: 10,
    borderBottomWidth: 2,
    borderBottomColor: 'transparent',
  },
  navLinkActive: { color: color.text, borderBottomColor: color.text },
  main: { gap: Layout.spacing.xl, paddingVertical: Layout.spacing.lg },
  footer: { borderTopWidth: 1, borderTopColor: color.line, paddingTop: Layout.spacing.md },
});
