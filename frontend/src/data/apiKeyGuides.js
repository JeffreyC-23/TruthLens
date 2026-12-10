/** In-app help for getting provider API keys (non-technical users). */

export const API_KEY_GUIDES = [
  {
    id: 'openai',
    envKey: 'OPENAI_API_KEY',
    name: 'OpenAI',
    shortName: 'GPT',
    color: '#10a37f',
    portalUrl: 'https://platform.openai.com/api-keys',
    signupUrl: 'https://platform.openai.com/signup',
    billingUrl: 'https://platform.openai.com/settings/organization/billing',
    steps: [
      {
        title: 'Create or sign in to OpenAI',
        body: 'Open the OpenAI Platform site. Use Google, Microsoft, or an email to make an account if you do not have one.',
        image: '/guides/openai-1.svg',
        caption: 'Sign up or log in on platform.openai.com',
      },
      {
        title: 'Add a payment method (required for API use)',
        body: 'OpenAI charges a small amount per analysis. Open Billing, add a card, and buy a few dollars of credit. Free ChatGPT Plus is different from the API — you still need API billing.',
        image: '/guides/openai-2.svg',
        caption: 'Billing → add payment → buy credits',
      },
      {
        title: 'Create an API key',
        body: 'Go to API keys → Create new secret key. Give it a name like “TruthLens”. Copy the key once — OpenAI will not show it again.',
        image: '/guides/openai-3.svg',
        caption: 'API keys → Create new secret key → Copy',
      },
      {
        title: 'Paste the key into TruthLens',
        body: 'Return here and paste the key in the OpenAI field below. Click Save keys. TruthLens stores it only on this computer.',
        image: '/guides/openai-4.svg',
        caption: 'Paste into Settings → Save keys',
      },
    ],
  },
  {
    id: 'gemini',
    envKey: 'GEMINI_API_KEY',
    name: 'Google Gemini',
    shortName: 'Gemini',
    color: '#4285f4',
    portalUrl: 'https://aistudio.google.com/apikey',
    signupUrl: 'https://aistudio.google.com/',
    billingUrl: 'https://aistudio.google.com/apikey',
    steps: [
      {
        title: 'Open Google AI Studio',
        body: 'Go to Google AI Studio and sign in with the Google account you want to use. This is free for many starter uses.',
        image: '/guides/gemini-1.svg',
        caption: 'Sign in at aistudio.google.com',
      },
      {
        title: 'Create an API key',
        body: 'Click Get API key (or API keys in the menu). Choose Create API key. If asked, create or pick a Google Cloud project — use the default if you are unsure.',
        image: '/guides/gemini-2.svg',
        caption: 'Get API key → Create API key',
      },
      {
        title: 'Copy the key',
        body: 'Click Copy next to your new key. Keep it private — anyone with the key can use your Google AI quota.',
        image: '/guides/gemini-3.svg',
        caption: 'Copy the key to your clipboard',
      },
      {
        title: 'Paste into TruthLens',
        body: 'Paste the key in the Google Gemini field below and click Save keys.',
        image: '/guides/gemini-4.svg',
        caption: 'Paste into Settings → Save keys',
      },
    ],
  },
  {
    id: 'anthropic',
    envKey: 'ANTHROPIC_API_KEY',
    name: 'Anthropic Claude',
    shortName: 'Claude',
    color: '#d97757',
    portalUrl: 'https://console.anthropic.com/settings/keys',
    signupUrl: 'https://console.anthropic.com/',
    billingUrl: 'https://console.anthropic.com/settings/billing',
    steps: [
      {
        title: 'Create or sign in to Anthropic',
        body: 'Open the Anthropic Console and sign up or log in. Use the same email you are comfortable billing to.',
        image: '/guides/anthropic-1.svg',
        caption: 'Sign in at console.anthropic.com',
      },
      {
        title: 'Add billing credits',
        body: 'Claude API usage is paid. Open Plans & Billing and add credits (even $5 is enough to try TruthLens).',
        image: '/guides/anthropic-2.svg',
        caption: 'Plans & Billing → buy credits',
      },
      {
        title: 'Create an API key',
        body: 'Open API Keys → Create Key. Name it “TruthLens”, create it, then copy the key immediately.',
        image: '/guides/anthropic-3.svg',
        caption: 'API Keys → Create Key → Copy',
      },
      {
        title: 'Paste into TruthLens',
        body: 'Paste the key in the Anthropic Claude field below and click Save keys. Keys stay on this computer only.',
        image: '/guides/anthropic-4.svg',
        caption: 'Paste into Settings → Save keys',
      },
    ],
  },
]
