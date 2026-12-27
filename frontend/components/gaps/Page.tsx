import { Link, usePathname } from 'expo-router';
import Head from 'expo-router/head';
import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { color, Fonts, Layout } from '@/constants/theme';
import { styles } from './styles';

const PORTFOLIO = 'https://www.mehdisdone.dev';
const NAV = [
  { href: '/', label: 'Live' },
  { href: '/gaps', label: 'Gaps' },
  { href: '/archive', label: 'Archive' },
  { href: '/method', label: 'Method' },
  { href: '/subscribe', label: 'Newsletter' },
] as const;
const PORTFOLIO_NAV = [
  { href: PORTFOLIO, label: 'Back to the portfolio' },
  { href: `${PORTFOLIO}/blogs`, label: 'Blog' },
  { href: `${PORTFOLIO}/#contact`, label: 'Contact' },
];

/** The side padding, the size of h1 and the fixed header are in app/+html.tsx. */
export function Page({ title, children }: { title: string; children: ReactNode }) {
  const pathname = usePathname();
  return (
    <ScrollView style={local.scroll} contentContainerStyle={local.content}>
      <Head>
        <title>{`${title} | Eyes`}</title>
      </Head>
      <View role="banner" style={local.header}>
        <Text style={local.wordmark}>
          {/* A Link would open another site in a new tab. */}
          <Text {...{ href: PORTFOLIO }} style={local.wordmarkLink}>
            Mehdi Alvi
          </Text>
          <Text style={local.slash}> / </Text>
          <Link href="/" style={local.wordmarkLink}>
            Eyes
          </Link>
        </Text>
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
        <Text style={[styles.small, local.footerText, { maxWidth: 640 }]}>
          Eyes lists topics that rose on open social networks while few publishers covered them. It
          makes no claim about why coverage is missing, or about whether any post is accurate.
        </Text>
        <View style={local.footerRow}>
          <Text style={[styles.small, local.footerText]}>Made by Muhammad Mehdi Alvi · Islamabad</Text>
          <View style={local.footerLinks}>
            {PORTFOLIO_NAV.map(({ href, label }) => (
              <Text key={href} {...{ href }} style={[styles.small, local.footerLink]}>
                {label}
              </Text>
            ))}
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const plainLink = { textDecorationLine: 'underline', textDecorationColor: 'transparent' } as const;

const local = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: color.background },
  content: { flexGrow: 1 },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    alignContent: 'center',
    justifyContent: 'space-between',
    columnGap: Layout.spacing.lg,
    minHeight: 64,
    backgroundColor: color.background,
    borderBottomWidth: 1,
    borderBottomColor: color.line,
  },
  wordmark: {
    color: color.text,
    fontFamily: Fonts?.display,
    fontSize: 20,
    lineHeight: 28,
    fontWeight: '500',
    letterSpacing: -0.4,
    paddingVertical: 10,
  },
  wordmarkLink: plainLink,
  slash: { color: color.tertiary },
  nav: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 20 },
  navLink: {
    ...plainLink,
    color: color.text,
    fontFamily: Fonts?.sans,
    fontSize: 15,
    lineHeight: 24,
    paddingVertical: 10,
  },
  navLinkActive: { textDecorationColor: color.text },
  main: { flexGrow: 1, gap: 72, paddingTop: 72, paddingBottom: 96 },
  footer: { gap: Layout.spacing.md, paddingVertical: Layout.spacing.lg, backgroundColor: color.paper },
  footerRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    columnGap: 48,
    rowGap: Layout.spacing.xs,
  },
  footerText: { color: color.paperSecondary },
  footerLinks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: Layout.spacing.lg },
  footerLink: { ...plainLink, color: color.background, paddingVertical: Layout.spacing.sm },
});
