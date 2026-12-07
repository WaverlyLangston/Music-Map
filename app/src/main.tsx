import { render } from 'preact';
import '@fontsource/instrument-serif/400.css';
import '@fontsource/dm-mono/400.css';
import '@fontsource/dm-mono/500.css';
import '@fontsource/overpass/700.css';
import './styles/theme.css';
import { App } from './App';
import { initHistory } from './state/history';

initHistory();
render(<App />, document.getElementById('app')!);
