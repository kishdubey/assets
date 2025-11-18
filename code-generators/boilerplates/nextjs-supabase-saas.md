# Next.js + Supabase SaaS Boilerplate

## Overview
Production-ready SaaS boilerplate with authentication, billing, admin dashboard, and deployment configuration.

## Stack
- **Frontend**: Next.js 14 (App Router), React, TailwindCSS, shadcn/ui
- **Backend**: Supabase (PostgreSQL, Auth, Storage, Edge Functions)
- **Payments**: Stripe (subscriptions + webhooks)
- **Deployment**: Vercel

## Features
✅ Authentication (email/password, OAuth: Google, GitHub)
✅ User dashboard
✅ Stripe subscription billing
✅ Admin panel (user management, analytics)
✅ Transactional emails (Resend)
✅ Database migrations
✅ Type-safe API routes
✅ SEO optimized
✅ Responsive design

## File Structure
```
project/
├── app/
│   ├── (auth)/
│   │   ├── login/
│   │   ├── signup/
│   │   └── reset-password/
│   ├── (dashboard)/
│   │   ├── dashboard/
│   │   ├── settings/
│   │   └── billing/
│   ├── (marketing)/
│   │   ├── page.tsx
│   │   ├── pricing/
│   │   └── blog/
│   ├── api/
│   │   ├── auth/
│   │   ├── stripe/webhook/
│   │   └── user/
│   └── layout.tsx
├── components/
│   ├── ui/          # shadcn components
│   ├── auth/
│   ├── dashboard/
│   └── marketing/
├── lib/
│   ├── supabase/
│   ├── stripe/
│   └── utils/
├── supabase/
│   ├── migrations/
│   └── functions/
└── public/
```

## Quick Start

### 1. Clone and Install
```bash
git clone <repo>
cd saas-app
npm install
```

### 2. Environment Variables
Create `.env.local`:
```env
# Supabase
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Stripe
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# App
NEXT_PUBLIC_APP_URL=http://localhost:3000

# Email (Resend)
RESEND_API_KEY=re_...
```

### 3. Database Setup
```bash
# Run migrations
npx supabase db push

# Seed database (optional)
npm run db:seed
```

### 4. Stripe Setup
```bash
# Create products
npm run stripe:products

# Listen to webhooks locally
stripe listen --forward-to localhost:3000/api/stripe/webhook
```

### 5. Run Development Server
```bash
npm run dev
```

## Core Files

### `lib/supabase/client.ts`
```typescript
import { createClientComponentClient } from '@supabase/auth-helpers-nextjs'
import { Database } from '@/types/supabase'

export const createClient = () => createClientComponentClient<Database>()
```

### `lib/supabase/server.ts`
```typescript
import { createServerComponentClient } from '@supabase/auth-helpers-nextjs'
import { cookies } from 'next/headers'
import { Database } from '@/types/supabase'

export const createServerClient = () => {
  const cookieStore = cookies()
  return createServerComponentClient<Database>({ cookies: () => cookieStore })
}
```

### `lib/stripe/config.ts`
```typescript
import Stripe from 'stripe'

export const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: '2023-10-16',
})

export const PLANS = {
  FREE: {
    name: 'Free',
    price: 0,
    priceId: null,
    features: ['Feature 1', 'Feature 2']
  },
  PRO: {
    name: 'Pro',
    price: 29,
    priceId: 'price_...',
    features: ['All Free features', 'Feature 3', 'Feature 4']
  },
  ENTERPRISE: {
    name: 'Enterprise',
    price: 99,
    priceId: 'price_...',
    features: ['All Pro features', 'Feature 5', 'Priority support']
  }
}
```

### `app/api/stripe/webhook/route.ts`
```typescript
import { stripe } from '@/lib/stripe/config'
import { createServerClient } from '@/lib/supabase/server'
import { headers } from 'next/headers'
import { NextResponse } from 'next/server'
import Stripe from 'stripe'

export async function POST(req: Request) {
  const body = await req.text()
  const signature = headers().get('stripe-signature')!

  let event: Stripe.Event

  try {
    event = stripe.webhooks.constructEvent(
      body,
      signature,
      process.env.STRIPE_WEBHOOK_SECRET!
    )
  } catch (err) {
    return NextResponse.json({ error: 'Webhook signature verification failed' }, { status: 400 })
  }

  const supabase = createServerClient()

  switch (event.type) {
    case 'checkout.session.completed':
      const session = event.data.object as Stripe.Checkout.Session

      await supabase
        .from('subscriptions')
        .upsert({
          user_id: session.metadata?.userId,
          stripe_customer_id: session.customer as string,
          stripe_subscription_id: session.subscription as string,
          plan: session.metadata?.plan,
          status: 'active'
        })
      break

    case 'customer.subscription.updated':
    case 'customer.subscription.deleted':
      const subscription = event.data.object as Stripe.Subscription

      await supabase
        .from('subscriptions')
        .update({
          status: subscription.status,
          cancel_at_period_end: subscription.cancel_at_period_end
        })
        .eq('stripe_subscription_id', subscription.id)
      break
  }

  return NextResponse.json({ received: true })
}
```

### `app/(dashboard)/dashboard/page.tsx`
```typescript
import { createServerClient } from '@/lib/supabase/server'
import { redirect } from 'next/navigation'

export default async function DashboardPage() {
  const supabase = createServerClient()

  const { data: { user } } = await supabase.auth.getUser()

  if (!user) {
    redirect('/login')
  }

  const { data: subscription } = await supabase
    .from('subscriptions')
    .select('*')
    .eq('user_id', user.id)
    .single()

  return (
    <div className="container mx-auto py-10">
      <h1 className="text-4xl font-bold mb-8">Dashboard</h1>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Current Plan</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{subscription?.plan || 'Free'}</p>
          </CardContent>
        </Card>

        {/* Add more dashboard cards */}
      </div>
    </div>
  )
}
```

## Database Schema

### Users (handled by Supabase Auth)

### Subscriptions
```sql
create table subscriptions (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid references auth.users not null,
  stripe_customer_id text unique,
  stripe_subscription_id text unique,
  plan text not null,
  status text not null,
  cancel_at_period_end boolean default false,
  created_at timestamp with time zone default timezone('utc'::text, now()),
  updated_at timestamp with time zone default timezone('utc'::text, now())
);

-- RLS policies
alter table subscriptions enable row level security;

create policy "Users can view own subscription"
  on subscriptions for select
  using (auth.uid() = user_id);
```

### User Profiles
```sql
create table profiles (
  id uuid references auth.users primary key,
  email text,
  full_name text,
  avatar_url text,
  created_at timestamp with time zone default timezone('utc'::text, now()),
  updated_at timestamp with time zone default timezone('utc'::text, now())
);

alter table profiles enable row level security;

create policy "Users can view own profile"
  on profiles for select
  using (auth.uid() = id);

create policy "Users can update own profile"
  on profiles for update
  using (auth.uid() = id);
```

## Deployment

### Vercel
1. Push code to GitHub
2. Import project in Vercel
3. Add environment variables
4. Deploy

### Supabase
1. Create project at supabase.com
2. Run migrations: `npx supabase db push`
3. Set up auth providers in Supabase dashboard

### Stripe
1. Set up products and prices in Stripe dashboard
2. Configure webhook endpoint: `https://your-domain.com/api/stripe/webhook`
3. Add webhook signing secret to env vars

## Customization Guide

### 1. Update Branding
- Replace logo in `public/logo.svg`
- Update colors in `tailwind.config.ts`
- Modify metadata in `app/layout.tsx`

### 2. Add Features
- Create new route in `app/(dashboard)/`
- Add database table in `supabase/migrations/`
- Add API route in `app/api/`

### 3. Modify Pricing
- Update `PLANS` in `lib/stripe/config.ts`
- Create corresponding prices in Stripe
- Update pricing page UI

## Testing

### Unit Tests
```bash
npm run test
```

### E2E Tests (Playwright)
```bash
npm run test:e2e
```

## Common Tasks

### Add OAuth Provider
1. Enable in Supabase dashboard
2. Configure OAuth app (Google, GitHub, etc.)
3. Add button in login page:
```typescript
<Button onClick={() => supabase.auth.signInWithOAuth({ provider: 'google' })}>
  Sign in with Google
</Button>
```

### Send Email
```typescript
import { Resend } from 'resend'

const resend = new Resend(process.env.RESEND_API_KEY)

await resend.emails.send({
  from: 'noreply@yourdomain.com',
  to: user.email,
  subject: 'Welcome!',
  react: <WelcomeEmail name={user.name} />
})
```

### Manage User Session
```typescript
// Client component
const supabase = createClient()
const { data: { session } } = await supabase.auth.getSession()

// Server component
const supabase = createServerClient()
const { data: { user } } = await supabase.auth.getUser()
```

## Performance Optimization
- Static generation for marketing pages
- Dynamic rendering for dashboard
- Image optimization with Next.js Image
- Database indexes on frequently queried columns
- Edge functions for time-sensitive operations

## Security Best Practices
- Row Level Security (RLS) enabled on all tables
- Server-side validation for all mutations
- Rate limiting on API routes
- CSRF protection
- Secure headers configuration

## Support & Resources
- [Next.js Docs](https://nextjs.org/docs)
- [Supabase Docs](https://supabase.com/docs)
- [Stripe Docs](https://stripe.com/docs)
- [shadcn/ui](https://ui.shadcn.com/)
