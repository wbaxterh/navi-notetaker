import {themes} from 'prism-react-renderer';

const repo = 'https://github.com/wbaxterh/navi-notetaker';
export default {
  title: 'Navi Notetaker',
  tagline: 'Local-first meeting notes by Huber Software',
  url: 'https://wbaxterh.github.io',
  baseUrl: '/navi-notetaker/',
  organizationName: 'wbaxterh',
  projectName: 'navi-notetaker',
  favicon: 'img/logo.png',
  trailingSlash: false,
  onBrokenLinks: 'throw',
  future: {v4: {useCssCascadeLayers: true}},
  presets: [['@pokedocs/preset', {
    branding: {
      brandColor: {light: '#176952', dark: '#85e3c0'},
      logo: 'img/logo.png', favicon: 'img/logo.png', colorMode: 'dark',
    },
    docs: {sidebarPath: './sidebars.js', routeBasePath: '/', editUrl: `${repo}/tree/main/website/`},
    theme: {customCss: './src/css/custom.css'},
  }]],
  themeConfig: {
    colorMode: {defaultMode: 'dark', respectPrefersColorScheme: true},
    navbar: {
      title: 'Navi', logo: {alt: 'Feathered orb', src: 'img/logo.png'},
      items: [
        {type: 'docSidebar', sidebarId: 'docs', position: 'left', label: 'Docs'},
        {type: 'doc', docId: 'roadmap', label: 'Roadmap', position: 'right'},
        {href: repo, label: 'GitHub', position: 'right'},
      ],
    },
    footer: {style: 'dark', copyright: 'Navi Notetaker · Huber Software · Apache-2.0'},
    prism: {theme: themes.github, darkTheme: themes.dracula},
  },
};
