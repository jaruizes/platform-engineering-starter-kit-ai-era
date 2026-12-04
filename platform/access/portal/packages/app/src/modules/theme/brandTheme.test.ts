import { brandCssVariables, createBrandTheme, defaultBrand, shade } from './brandTheme';

describe('brand theme', () => {
  it('derives the themes from the two brand colors', () => {
    expect(shade('#FF4745', 0)).toBe('#ff4745');
    expect(shade('#000000', 1)).toBe('#ffffff');
    const light = createBrandTheme(defaultBrand, 'light');
    expect(light.getTheme('v5')?.palette.primary.main).toBe('#FF4745');
    expect(light.getTheme('v5')?.palette.text.primary).toBe('#181F2C');
    expect(createBrandTheme(defaultBrand, 'dark').getTheme('v5')?.palette.background.default).toBe('#181F2C');
    expect(brandCssVariables(defaultBrand, 'light')).toContain('--bui-bg-solid:#FF4745;');
  });
});
