import { Pressable, StyleSheet, Text, View } from 'react-native';

import { styles } from '@/components/gaps/styles';
import { color, Layout } from '@/constants/theme';

interface Props<K extends string> {
  label: string;
  options: readonly (readonly [key: K, label: string])[];
  value: K;
  onChange: (key: K) => void;
}

export function Chips<K extends string>({ label, options, value, onChange }: Props<K>) {
  return (
    <View role="group" aria-label={label} style={local.row}>
      {options.map(([key, text]) => {
        const pressed = key === value;
        return (
          <Pressable
            key={key}
            role="button"
            {...{ 'aria-pressed': pressed }}
            onPress={() => onChange(key)}
            style={[local.chip, pressed && local.pressed]}>
            <Text style={[styles.dense, pressed && local.pressedText]}>{text}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const local = StyleSheet.create({
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: Layout.spacing.sm,
    paddingHorizontal: 12,
    paddingVertical: Layout.spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: color.line,
  },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: Layout.spacing.xs,
    borderWidth: 1,
    borderColor: color.tertiary,
    borderRadius: 14,
  },
  pressed: { backgroundColor: color.text, borderColor: color.text },
  pressedText: { color: color.background },
});
