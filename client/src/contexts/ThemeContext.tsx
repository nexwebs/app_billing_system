import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';

type Theme = 'light' | 'midnight' | 'system';
type ResolvedTheme = 'light' | 'midnight';

interface ThemeProviderProps {
  children: ReactNode;
  defaultTheme?: Theme;
  storageKey?: string;
}

interface ThemeContextType {
  theme: Theme;
  setTheme: (theme: Theme) => void;
  resolvedTheme: ResolvedTheme;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

export function ThemeProvider({
  children,
  defaultTheme = 'system',
  storageKey = 'vite-ui-theme',
}: ThemeProviderProps) {
  const [theme, setTheme] = useState<Theme>(() => {
    const stored = localStorage.getItem(storageKey);
    // Convertir tema antiguo 'dark' a 'midnight'
    if (stored === 'dark') {
      localStorage.setItem(storageKey, 'midnight');
      return 'midnight';
    }
    return (stored as Theme) || defaultTheme;
  });

  const [resolvedTheme, setResolvedTheme] = useState<ResolvedTheme>('light');

  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove('light', 'midnight', 'dark');

    let resolved: ResolvedTheme;
    if (theme === 'system') {
      // Sistema detecta preferencia del OS: dark = midnight, light = light
      resolved = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'midnight' : 'light';
    } else {
      resolved = theme;
    }

    root.classList.add(resolved);
    setResolvedTheme(resolved);
  }, [theme]);

  const value = {
    theme,
    resolvedTheme,
    setTheme: (newTheme: Theme) => {
      localStorage.setItem(storageKey, newTheme);
      setTheme(newTheme);
    },
  };

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};