# (i18n)

## Overview

This project uses `react-i18next` for internationalization, supporting Chinese and English language switching. Translation files are organized by functional modules for easy maintenance and extension.

## File Structure

```
src/i18n/
├── index.ts                 # i18n configuration file
├── locales/
│   ├── en/                 # English translations
│   │   ├── common.json     # Common translations
│   │   ├── home.json       # Home page translations
│   │   ├── canvas.json     # Canvas page translations
│   │   ├── chat.json       # Chat functionality translations
│   │   └── settings.json   # Settings page translations
│   └── zh/                 # Chinese translations
│       ├── common.json
│       ├── home.json
│       ├── canvas.json
│       ├── chat.json
│       └── settings.json
└── README.md               # This documentation
```

## Basic Usage

### 1. Using Translations in Components

```tsx
import { useTranslation } from 'react-i18next'

function MyComponent() {
  const { t } = useTranslation()

  return (
    <div>
      <h1>{t('title')}</h1>
    </div>
  )
}
```

### 2. Using Nested Keys

```tsx
// In translation files:
// {
//   "buttons": {
//     "save": "Save",
//     "cancel": "Cancel"
//   }
// }

const { t } = useTranslation()
return <button>{t('common:buttons.save')}</button>
```

### 3. Using Interpolation

```tsx
// In translation files:
// {
//   "welcome": "Welcome, {{name}}!"
// }

const { t } = useTranslation()
return <div>{t('common:welcome', { name: 'Creative Forge' })}</div>
```

### 4. Language Switching

```tsx
import { useLanguage } from '@/hooks/use-language'

function LanguageButton() {
  const { changeLanguage, currentLanguage } = useLanguage()

  return (
    <button
      onClick={() => changeLanguage(currentLanguage === 'zh-CN' ? 'en' : 'zh-CN')}
    >
      {currentLanguage === 'zh-CN' ? 'English' : '中文'}
    </button>
  )
}
```

## Namespace Description

- **common**: Common translations, including buttons, messages, navigation, etc.
- **home**: Home page related translations
- **canvas**: Canvas functionality related translations
- **chat**: Chat functionality related translations
- **settings**: Settings page related translations

## Translation Key Naming Conventions

1. Use camelCase naming: `newCanvas`
2. Nested objects use dot separation: `buttons.save`
3. Action related: `create`, `edit`, `delete`, `save`
4. Status related: `loading`, `success`, `error`
5. Message related: `messages.success`, `messages.error`

## Adding New Translations

1. Add new key-value pairs in the corresponding English JSON file
2. Add corresponding translations in the Chinese JSON file
3. Use `t('newKey')` in components to call

## Component Usage Examples

### Language Switcher Component

```tsx
import { LanguageSwitcher } from '@/components/common/LanguageSwitcher'

function Header() {
  return (
    <div className="header">
      <LanguageSwitcher />
    </div>
  )
}
```

### Custom Hook

```tsx
import { useLanguage } from '@/hooks/use-language'

function MyComponent() {
  const { currentLanguage, changeLanguage, isEnglish, isChinese } = useLanguage()

  // Execute different logic based on current language
  if (isEnglish) {
    // English logic
  }

  if (isChinese) {
    // Chinese logic
  }
}
```

## Important Notes

1. Restart the development server after modifying translation files
2. Ensure keys in Chinese and English translation files are consistent
3. Use meaningful key names, avoid meaningless names like `text1`, `label2`
4. For long text, consider breaking it into segments for easier maintenance
5. When dealing with plural forms, consider using i18next's plural functionality
