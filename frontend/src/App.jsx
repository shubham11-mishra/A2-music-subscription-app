import { useEffect, useState } from "react";
import axios from "axios";
import "./App.css";
import { API_BASE_URL, ACTIVE_BACKEND } from "./config";


function App() {
  const [page, setPage] = useState("login");
  const [user, setUser] = useState(null);

  const [loginForm, setLoginForm] = useState({
    email: "",
    password: "",
  });

  const [registerForm, setRegisterForm] = useState({
    email: "",
    user_name: "",
    password: "",
  });

  const [queryForm, setQueryForm] = useState({
    title: "",
    artist: "",
    year: "",
    album: "",
  });

  const [subscriptions, setSubscriptions] = useState([]);
  const [queryResults, setQueryResults] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (user) {
      fetchSubscriptions(user.email);
    }
  }, [user]);

  const handleLogin = async (event) => {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.post(`${API_BASE_URL}/login`, loginForm);
      setUser(response.data.user);
      setPage("main");
      setMessage("");
    } catch (error) {
      setMessage(error.response?.data?.message || "email or password is invalid");
    }
  };

  const handleRegister = async (event) => {
    event.preventDefault();
    setMessage("");

    try {
      await axios.post(`${API_BASE_URL}/register`, registerForm);
      setMessage("Registration successful. Please login.");
      setPage("login");
    } catch (error) {
      setMessage(error.response?.data?.message || "Registration failed");
    }
  };

  const handleQuery = async (event) => {
    event.preventDefault();
    setMessage("");
    setQueryResults([]);

    const params = {};
    Object.entries(queryForm).forEach(([key, value]) => {
      if (value.trim()) {
        params[key] = value.trim();
      }
    });

    if (Object.keys(params).length === 0) {
      setMessage("At least one field must be completed");
      return;
    }

    try {
      const response = await axios.get(`${API_BASE_URL}/music`, { params });
      setQueryResults(response.data.items || []);
      setMessage("");
    } catch (error) {
      setMessage(error.response?.data?.message || "No result is retrieved. Please query again");
    }
  };

  const fetchSubscriptions = async (email) => {
    try {
      const response = await axios.get(`${API_BASE_URL}/subscriptions`, {
        params: { email },
      });
      setSubscriptions(response.data.items || []);
    } catch {
      setSubscriptions([]);
    }
  };

  const handleSubscribe = async (song) => {
    if (!user) return;

    try {
      await axios.post(`${API_BASE_URL}/subscriptions`, {
        email: user.email,
        artist: song.artist,
        song_id: song.song_id,
        title: song.title,
        year: song.year,
        album: song.album,
        s3_image_key: song.s3_image_key,
        s3_image_url: song.s3_image_url,
        img_url: song.img_url,
      });

      setMessage("Song subscribed successfully");
      fetchSubscriptions(user.email);
    } catch (error) {
      setMessage(error.response?.data?.message || "Subscription failed");
    }
  };

  const handleRemove = async (song) => {
    if (!user) return;

    try {
      await axios.delete(`${API_BASE_URL}/subscriptions`, {
        params: {
          email: user.email,
          song_id: song.song_id,
        },
      });

      setMessage("Subscription removed successfully");
      fetchSubscriptions(user.email);
    } catch (error) {
      setMessage(error.response?.data?.message || "Remove failed");
    }
  };

  const handleLogout = () => {
    setUser(null);
    setSubscriptions([]);
    setQueryResults([]);
    setMessage("");
    setPage("login");
  };

  const renderSongCard = (song, actionType) => (
    <div className="song-card" key={`${song.artist}-${song.song_id}`}>
      <img src={song.image_url || song.s3_image_url || song.img_url} alt={song.artist} />
      <div className="song-info">
        <h3>{song.title}</h3>
        <p><strong>Artist:</strong> {song.artist}</p>
        <p><strong>Album:</strong> {song.album}</p>
        <p><strong>Year:</strong> {song.year}</p>
      </div>

      {actionType === "subscribe" && (
        <button onClick={() => handleSubscribe(song)}>Subscribe</button>
      )}

      {actionType === "remove" && (
        <button className="danger" onClick={() => handleRemove(song)}>Remove</button>
      )}
    </div>
  );

  if (page === "login") {
    return (
      <div className="page">
        <div className="auth-card">
          <h1>🎵 Music Subscription</h1>
          <h2>Login</h2>

          {message && <p className="message">{message}</p>}

          <form onSubmit={handleLogin}>
            <input
              type="email"
              placeholder="Email"
              value={loginForm.email}
              onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
              required
            />

            <input
              type="password"
              placeholder="Password"
              value={loginForm.password}
              onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
              required
            />

            <button type="submit">Login</button>
          </form>

          <p>
            New user?{" "}
            <button className="link-button" onClick={() => {
              setMessage("");
              setPage("register");
            }}>
              Register here
            </button>
          </p>
        </div>
      </div>
    );
  }

  if (page === "register") {
    return (
      <div className="page">
        <div className="auth-card">
          <h1>🎵 Music Subscription</h1>
          <h2>Register</h2>

          {message && <p className="message">{message}</p>}

          <form onSubmit={handleRegister}>
            <input
              type="email"
              placeholder="Email"
              value={registerForm.email}
              onChange={(e) => setRegisterForm({ ...registerForm, email: e.target.value })}
              required
            />

            <input
              type="text"
              placeholder="Username"
              value={registerForm.user_name}
              onChange={(e) => setRegisterForm({ ...registerForm, user_name: e.target.value })}
              required
            />

            <input
              type="password"
              placeholder="Password"
              value={registerForm.password}
              onChange={(e) => setRegisterForm({ ...registerForm, password: e.target.value })}
              required
            />

            <button type="submit">Register</button>
          </form>

          <p>
            Already registered?{" "}
            <button className="link-button" onClick={() => {
              setMessage("");
              setPage("login");
            }}>
              Back to login
            </button>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="main-page">
      <header className="header">
        <div>
          <h1>🎧 Music Subscription App</h1>
          <p>Welcome, <strong>{user?.user_name}</strong></p>
          <p className="backend-label">Connected backend: {ACTIVE_BACKEND.toUpperCase()}</p>
        </div>
        <button onClick={handleLogout}>Logout</button>
      </header>

      {message && <p className="message main-message">{message}</p>}

      <section className="section">
        <h2>My Subscriptions</h2>

        {subscriptions.length === 0 ? (
          <p className="empty-text">No subscribed songs yet.</p>
        ) : (
          <div className="song-grid">
            {subscriptions.map((song) => renderSongCard(song, "remove"))}
          </div>
        )}
      </section>

      <section className="section">
        <h2>Query Music</h2>

        <form className="query-form" onSubmit={handleQuery}>
          <input
            type="text"
            placeholder="Title"
            value={queryForm.title}
            onChange={(e) => setQueryForm({ ...queryForm, title: e.target.value })}
          />

          <input
            type="text"
            placeholder="Artist"
            value={queryForm.artist}
            onChange={(e) => setQueryForm({ ...queryForm, artist: e.target.value })}
          />

          <input
            type="number"
            placeholder="Year"
            value={queryForm.year}
            onChange={(e) => setQueryForm({ ...queryForm, year: e.target.value })}
          />

          <input
            type="text"
            placeholder="Album"
            value={queryForm.album}
            onChange={(e) => setQueryForm({ ...queryForm, album: e.target.value })}
          />

          <button type="submit">Query</button>
        </form>

        <div className="song-grid">
          {queryResults.map((song) => renderSongCard(song, "subscribe"))}
        </div>
      </section>
    </div>
  );
}

export default App;