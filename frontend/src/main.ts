import '@fontsource/anuphan/400.css'
import '@fontsource/anuphan/500.css'
import '@fontsource/anuphan/600.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/ibm-plex-mono/500.css'
import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'
import './app.css'

import { createApp } from 'vue'
import { createVuetify } from 'vuetify'
import { th } from 'vuetify/locale'
import App from './App.vue'

const vuetify = createVuetify({
  locale: { locale: 'th', messages: { th } },
  theme: {
    defaultTheme: 'light',
    themes: {
      light: {
        dark: false,
        colors: {
          primary: '#1b2a41',
          background: '#eef1f5',
          surface: '#ffffff',
          error: '#b91c1c',
          success: '#15803d',
          warning: '#b45309',
          info: '#1f5fbf',
        },
      },
    },
  },
})

createApp(App).use(vuetify).mount('#app')
