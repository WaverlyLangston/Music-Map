import { NavBar } from './components/NavBar';
import { ToastHost } from './components/Toast';
import { DidYouGo } from './components/DidYouGo';
import { AddToCalendar } from './components/AddToCalendar';
import { MapPage } from './pages/MapPage';
import { SearchPage } from './pages/SearchPage';
import { ProfilePage } from './pages/ProfilePage';
import { session } from './state/session';
import { goTo } from './state/history';
import { layout, mapAlwaysShown } from './state/layout';
import './components/shell.css';
import './components/desktop.css';

export function App() {
  const page = session.value.page;
  const peek = mapAlwaysShown(layout.value) && page !== 'map';
  return (
    <div class="shell">
      <main class="pages">
        <ProfilePage visible={page === 'profile'} />
        <MapPage visible={page === 'map'} />
        <SearchPage visible={page === 'search'} />
        {/* desktop layouts A/B: the map stays visible beside the other pages; clicking it goes back to it */}
        {peek && <button class="map-peek" aria-label="Back to the map" onClick={() => goTo('map')} />}
      </main>
      <NavBar page={page} onSelect={goTo} />
      <ToastHost />
      <DidYouGo />
      <AddToCalendar />
    </div>
  );
}
