import { personToken, TOKEN_SECRET } from './scaffolder';

const signedIn = (type: string) => ({
  getInitiatorCredentials: async () => ({ principal: { type, userEntityRef: 'user:default/marta' } }),
});

describe('personToken', () => {
  it('calls the platform API with the token of the signed-in person', async () => {
    expect(await personToken({ ...signedIn('user'), secrets: { [TOKEN_SECRET]: 'martas-token' } })).toBe(
      'martas-token',
    );
  });

  it('asks the person to sign in when the form sent no token', async () => {
    await expect(personToken({ ...signedIn('user'), secrets: {} })).rejects.toThrow(/sign in/);
  });

  it('never runs a template for something that is not a person', async () => {
    await expect(
      personToken({ ...signedIn('service'), secrets: { [TOKEN_SECRET]: 'x' } }),
    ).rejects.toThrow(/AI agents use the platform MCP server/);
  });
});

describe('platform:agent:run', () => {
  const { createAgentRunAction } = require('./scaffolder');

  function context(input: Record<string, unknown>) {
    const outputs: Record<string, unknown> = {};
    return {
      outputs,
      ctx: {
        ...signedIn('user'),
        input,
        secrets: { [TOKEN_SECRET]: 'martas-token' },
        logger: { info: jest.fn(), warn: jest.fn() },
        output: (key: string, value: unknown) => {
          outputs[key] = value;
        },
      } as any,
    };
  }

  it('runs the agent as the person and waits for its pull request', async () => {
    const api = {
      runAgent: jest.fn(async () => ({ status: 'accepted', task: 'version-upgrade-1', repository: 'legacy-orders-service' })),
      agentTask: jest
        .fn()
        .mockResolvedValueOnce({ status: 'running', task: 'version-upgrade-1' })
        .mockResolvedValueOnce({
          status: 'succeeded',
          task: 'version-upgrade-1',
          result: { status: 'succeeded', output: 'pull-request', summary: 'Spring Boot 3.5',
                    pullRequest: { number: 1, url: 'http://localhost:3000/platform/legacy-orders-service/pulls/1' } },
        }),
    };
    const { ctx, outputs } = context({
      agent: 'version-upgrade',
      parameters: { repository: 'component:default/legacy-orders-service', target: '' },
    });
    await createAgentRunAction(api, { pollMs: 0, maxWaitMs: 1000 }).handler(ctx);
    expect(api.runAgent).toHaveBeenCalledWith('martas-token', 'version-upgrade', { repository: 'legacy-orders-service' });
    expect(outputs).toMatchObject({ task: 'version-upgrade-1', status: 'succeeded', summary: 'Spring Boot 3.5' });
    expect(outputs.url).toMatch(/pulls\/1$/);
  });

  it('sends the repositories of a multiple picker as names separated by commas', async () => {
    const api = {
      runAgent: jest.fn(async () => ({ status: 'accepted', task: 'capability-proposer-1', repository: 'platform-starter-kit' })),
      agentTask: jest.fn(async () => ({ status: 'succeeded', task: 'capability-proposer-1', result: { output: 'no-changes' } })),
    };
    const { ctx } = context({
      agent: 'capability-proposer',
      parameters: { repositories: ['component:default/orders', 'component:default/payments'], focus: '', maxProposals: 3 },
    });
    await createAgentRunAction(api, { pollMs: 0, maxWaitMs: 1000 }).handler(ctx);
    expect(api.runAgent).toHaveBeenCalledWith('martas-token', 'capability-proposer', {
      repositories: 'orders,payments',
      maxProposals: 3,
    });
  });

  it('follows the task with its follow token, not the person\'s token that expires', async () => {
    const api = {
      runAgent: jest.fn(async () => ({ status: 'accepted', task: 'api-docs-2', repository: 'x', follow: 'f-token' })),
      agentTask: jest.fn(async () => {
        throw new Error('Invalid token: Signature has expired');
      }),
      followAgentTask: jest.fn(async () => ({
        status: 'succeeded',
        task: 'api-docs-2',
        result: { status: 'succeeded', output: 'pull-request', pullRequest: { number: 2, url: 'http://git/pulls/2' } },
      })),
    };
    const { ctx, outputs } = context({ agent: 'api-docs', parameters: { repository: 'x' } });
    await createAgentRunAction(api, { pollMs: 0, maxWaitMs: 1000 }).handler(ctx);
    expect(api.followAgentTask).toHaveBeenCalledWith('api-docs-2', 'f-token');
    expect(api.agentTask).not.toHaveBeenCalled();
    expect(outputs.url).toBe('http://git/pulls/2');
  });

  it('fails the task with the reason the agent gave', async () => {
    const api = {
      runAgent: jest.fn(async () => ({ status: 'accepted', task: 'api-docs-1', repository: 'x' })),
      agentTask: jest.fn(async () => ({ status: 'failed', task: 'api-docs-1', result: { status: 'failed', error: 'No model access' } })),
    };
    const { ctx } = context({ agent: 'api-docs', parameters: { repository: 'x' } });
    await expect(createAgentRunAction(api, { pollMs: 0, maxWaitMs: 1000 }).handler(ctx)).rejects.toThrow(/No model access/);
  });
});
