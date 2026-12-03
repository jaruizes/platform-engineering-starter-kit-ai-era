export interface Config {
  app?: {
    /**
     * The look of the portal for one organization. It is read from
     * branding/branding.yaml, so a client gets its own portal without
     * changing code. See branding/README.md.
     */
    branding?: {
      /**
       * Image in the sidebar when it is open, a file of the branding folder.
       * @visibility frontend
       */
      logo?: string;
      /**
       * Image in the sidebar when it is closed, a file of the branding folder.
       * @visibility frontend
       */
      logoIcon?: string;
      /**
       * Browser tab icon (.ico, .png or .svg), a file of the branding folder.
       * @visibility frontend
       */
      favicon?: string;
      /**
       * Logos for the dark theme, files of the branding folder.
       * @visibility frontend
       */
      logoOnDark?: string;
      /** @visibility frontend */
      logoIconOnDark?: string;
      /** The colors and the font of the light and dark themes. */
      theme?: {
        /** Buttons, links and the selected item. @visibility frontend */
        primary?: string;
        /** Text, titles and dark parts. @visibility frontend */
        dark?: string;
        /** CSS font-family list, brand font first. @visibility frontend */
        fontFamily?: string;
        /**
         * Font files of the branding folder, served by the portal.
         * @visibility frontend
         */
        fonts?: Array<{
          /** @visibility frontend */
          family: string;
          /** @visibility frontend */
          file: string;
          /** @visibility frontend */
          weight?: number;
          /** @visibility frontend */
          style?: string;
        }>;
      };
      /**
       * The texts of the home page: title, subtitle, status, the title and
       * line of each section and the quick actions. See branding.yaml.
       * @deepVisibility frontend
       */
      home?: {
        title?: string;
        subtitle?: string;
        status?: string;
        sections?: Record<string, { title?: string; subtitle?: string; empty?: string }>;
        quickActions?: Array<{ icon?: string; title: string; text: string; template: string }>;
      };
      /** The header of the Self Service page. */
      selfService?: {
        /** @visibility frontend */
        title?: string;
        /** @visibility frontend */
        subtitle?: string;
      };
      /**
       * The Docs page: cross-cutting documentation (platform and standards)
       * and each service's own, with what makes an entity cross-cutting.
       * @deepVisibility frontend
       */
      docs?: {
        platform?: {
          title?: string;
          subtitle?: string;
          empty?: string;
          kinds?: string[];
          types?: string[];
          tags?: string[];
        };
        services?: { title?: string; subtitle?: string; empty?: string };
      };
      /** The page shown before signing in. */
      signIn?: {
        /** Greeting. @visibility frontend */
        title?: string;
        /** Line under the greeting. @visibility frontend */
        message?: string;
        /** Text of the sign-in button. @visibility frontend */
        button?: string;
        /** Small text under the button. @visibility frontend */
        footnote?: string;
        /** Image of the left half, a file of the branding folder. @visibility frontend */
        illustration?: string;
        /** Username label of the Keycloak sign-in window. */
        username?: string;
        /** Password label of the Keycloak sign-in window. */
        password?: string;
      };
    };
  };
}
