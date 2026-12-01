import { fireEvent, screen, waitFor } from '@testing-library/react';
import { configApiRef } from '@backstage/frontend-plugin-api';
import { mockApis, renderInTestApp, TestApiProvider } from '@backstage/frontend-test-utils';
import { platformIdentityApiRef } from '@internal/backstage-plugin-platform';
import { BrandedSignInPage } from '.';

const config = mockApis.config({
  data: {
    app: {
      title: 'Platform Starter Kit',
      baseUrl: 'http://localhost:7007',
      branding: {
        logo: 'logo.svg',
        signIn: { illustration: 'art.svg', title: '¡Hola de nuevo!', button: 'Acceder' },
      },
    },
  },
});

describe('BrandedSignInPage', () => {
  it('shows the branding and signs in with the platform identity', async () => {
    const getBackstageIdentity = jest.fn(async ({ optional }: { optional?: boolean }) =>
      optional ? undefined : { token: 't', identity: { type: 'user' as const, userEntityRef: 'user:default/ana', ownershipEntityRefs: [] } },
    );
    const identity = { getBackstageIdentity, getProfile: async () => ({ displayName: 'Ana' }) };
    const onSignInSuccess = jest.fn();

    await renderInTestApp(
      <TestApiProvider apis={[[configApiRef, config], [platformIdentityApiRef, identity as any]]}>
        <BrandedSignInPage onSignInSuccess={onSignInSuccess} />
      </TestApiProvider>,
    );

    expect(await screen.findByText('¡Hola de nuevo!')).toBeInTheDocument();
    expect(screen.getByAltText('Platform Starter Kit')).toHaveAttribute('src', '/branding/logo.svg');
    fireEvent.click(screen.getByText('Acceder'));
    await waitFor(() => expect(onSignInSuccess).toHaveBeenCalled());
    expect(getBackstageIdentity).toHaveBeenLastCalledWith({ instantPopup: true, optional: false });
  });
});
