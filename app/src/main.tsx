import { render } from 'preact';
import '@fontsource/instrument-serif/400.css';
import '@fontsource/dm-mono/400.css';
import '@fontsource/dm-mono/500.css';
import '@fontsource/overpass/700.css';
import './styles/theme.css';
import { App } from './App';
import { initHistory } from './state/history';
import { initLayout } from './state/layout';
import { captureAuthCallback, initAccount } from './state/account';

// Magic-link tokens come back in the URL; take them out before the router rewrites it (no-op without accounts).
captureAuthCallback();
initHistory();
initLayout();
render(<App />, document.getElementById('app')!);
void initAccount();
