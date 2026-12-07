import { NavBar } from './components/NavBar';
import { ToastHost } from './components/Toast';
import { DidYouGo } from './components/DidYouGo';
import { MapPage } from './pages/MapPage';
import { SearchPage } from './pages/SearchPage';
import { ProfilePage } from './pages/ProfilePage';
import { session } from './state/session';
import { goTo } from './state/history';
import './components/shell.css';

export function App() {
  const page = session.value.page;
  return (
    <div class="shell">
      <main class="pages">
        <ProfilePage visible={page === 'profile'} />
        <MapPage visible={page === 'map'} />
        <SearchPage visible={page === 'search'} />
      </main>
      <NavBar page={page} onSelect={goTo} />
      <ToastHost />
      <DidYouGo />
    </div>
  );
}
