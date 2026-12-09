import type { ConfigType } from '@plone/registry';
import installSettings from './config/settings';
import { AppShell } from './components/AppShell';

function applyConfig(config: ConfigType) {
  installSettings(config);
  config.addonRoutes = [
    ...(config.addonRoutes || []),
    { path: '/credenciamento', component: AppShell },
    { path: '/credenciamento/*', component: AppShell },
  ];

  return config;
}

export default applyConfig;
