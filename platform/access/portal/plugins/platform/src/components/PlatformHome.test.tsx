import { screen } from '@testing-library/react';
import { configApiRef, fetchApiRef } from '@backstage/frontend-plugin-api';
import {
  mockApis,
  renderInTestApp,
  TestApiProvider,
} from '@backstage/frontend-test-utils';
import { platformIdentityApiRef } from '../identity';
import type { Overview } from '../types';
import { PlatformHome } from './PlatformHome';

const now = new Date().toISOString();
const overview: Overview = {
  identity: { person: 'ana', teams: ['platform-team'], roles: ['approver'] },
  scope: 'all teams',
  metrics: {
    active_environments: 3,
    agent_share: 67,
    agent_requests: 4,
    agent_first_time_pass_rate: 75,
    denied_by_policy: 1,
    pending_approvals: 1,
    daily_cost_eur: 12.5,
    agent_daily_cost_eur: 8,
    cost_by_team: { checkout: 8, payments: 4.5 },
  },
  environments: [
    {
      name: 'checkout-pr-42',
      team: 'checkout',
      size: 'medium',
      ready: true,
      estimated_daily_cost_eur: 8,
      requested_by: 'claude-code',
      requester_type: 'agent',
      on_behalf_of: 'marta',
      expires_at: new Date(Date.now() + 24 * 3600000).toISOString(),
    },
  ],
  services: [],
  approvals: [
    {
      id: 'a1',
      status: 'pending',
      agent: 'claude-code',
      on_behalf_of: 'marta',
      reason: 'large environments need an approver',
      can_decide: true,
      request: {
        name: 'checkout-load',
        team: 'checkout',
        size: 'large',
        ttlHours: 24,
      },
      created_at: now,
    },
  ],
  activity: [
    {
      time: now,
      component: 'platform-api',
      action: 'RequestAccepted',
      subject: 'checkout-pr-42',
      message: 'claude-code got environment checkout-pr-42 for marta',
      actor: 'agent:claude-code',
      requester_type: 'agent',
      on_behalf_of: 'marta',
      warning: false,
    },
  ],
};

describe('PlatformHome', () => {
  it('shows the person, the metrics, the approvals, the activity and how to connect an agent', async () => {
    const fetchApi = {
      fetch: jest.fn(
        async () => new Response(JSON.stringify(overview), { status: 200 }),
      ),
    };
    const identity = {
      getAccessToken: async () => 'token',
      getProfile: async () => ({ displayName: 'Ana García' }),
    };
    await renderInTestApp(
      <TestApiProvider
        apis={[
          [fetchApiRef, fetchApi],
          [platformIdentityApiRef, identity as any],
          [
            configApiRef,
            mockApis.config({
              data: { app: { baseUrl: 'https://demo.example.com:7007' } },
            }),
          ],
        ]}
      >
        <PlatformHome
          title="Platform Starter Kit"
          subtitle="Golden Paths for people and agents"
        />
      </TestApiProvider>,
    );

    expect(await screen.findByText(/, Ana$/)).toBeInTheDocument();
    expect(await screen.findByText('67%')).toBeInTheDocument();
    expect(screen.getByText('€12.50')).toBeInTheDocument();
    expect(screen.getByText('checkout-load')).toBeInTheDocument();
    expect(
      screen.getByText('claude-code got environment checkout-pr-42 for marta'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Ephemeral environment').closest('a'),
    ).toHaveAttribute(
      'href',
      '/create/templates/default/ephemeral-environment',
    );
    expect(
      screen.getByText(
        /claude mcp add .* platform https:\/\/demo\.example\.com:8081\/mcp/,
      ),
    ).toBeInTheDocument();
  });
});
