(() => {
  const apiUrl = (window.CUEVANATV_API_URL || "http://127.0.0.1:4000").replace(/\/+$/, "");
  const loginPanel = document.querySelector("#login-panel");
  const catalogPanel = document.querySelector("#catalog-panel");
  const loginForm = document.querySelector("#login-form");
  const loginStatus = document.querySelector("#login-status");
  const movieForm = document.querySelector("#movie-form");
  const movieList = document.querySelector("#movie-list");
  const statusMessage = document.querySelector("#status-message");
  const emptyState = document.querySelector("#empty-state");
  const logoutButton = document.querySelector("#logout-button");
  const cancelEditButton = document.querySelector("#cancel-edit");
  let token = "";
  let movies = [];

  async function request(path, options = {}) {
    const headers = { Accept: "application/json", ...options.headers };
    if (options.body) headers["Content-Type"] = "application/json";
    if (token) headers.Authorization = `Bearer ${token}`;

    let response;
    try {
      response = await fetch(`${apiUrl}${path}`, { ...options, headers });
    } catch {
      throw new Error("No se pudo conectar con la API. Revisa la conexión e inténtalo de nuevo.");
    }

    const text = await response.text();
    let data = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = { detail: text };
      }
    }
    if (!response.ok) {
      throw new Error(data?.detail || `La API respondió con el estado ${response.status}.`);
    }
    return data;
  }

  function showMessage(message, isError = false) {
    statusMessage.textContent = message;
    statusMessage.classList.toggle("error", isError);
  }

  function showLoginMessage(message, isError = false) {
    loginStatus.textContent = message;
    loginStatus.classList.toggle("error", isError);
  }

  function setAuthenticated(isAuthenticated) {
    loginPanel.classList.toggle("hidden", isAuthenticated);
    catalogPanel.classList.toggle("hidden", !isAuthenticated);
    logoutButton.classList.toggle("hidden", !isAuthenticated);
  }

  async function loadMovies(category = "") {
    showMessage("Cargando catálogo…");
    try {
      const path = category
        ? `/movies/?category=${encodeURIComponent(category)}`
        : "/movies";
      const result = await request(path);
      movies = Array.isArray(result) ? result : [];
      renderMovies();
      showMessage(category ? `Filtro aplicado: ${category}` : "Catálogo actualizado.");
    } catch (error) {
      showMessage(error.message, true);
    }
  }

  function renderMovies() {
    movieList.replaceChildren();
    document.querySelector("#movie-count").textContent =
      `${movies.length} ${movies.length === 1 ? "película" : "películas"}`;
    emptyState.classList.toggle("hidden", movies.length > 0);

    for (const movie of movies) {
      const card = document.createElement("article");
      card.className = "movie-card";
      const details = document.createElement("div");
      const title = document.createElement("h4");
      title.textContent = movie.title;
      const meta = document.createElement("p");
      meta.className = "movie-meta";
      meta.textContent = `${movie.year} · ${movie.category} · ★ ${movie.rating}`;
      const overview = document.createElement("p");
      overview.className = "movie-overview";
      overview.textContent = movie.overview;
      details.append(title, meta, overview);

      const actions = document.createElement("div");
      actions.className = "movie-actions";
      const editButton = document.createElement("button");
      editButton.className = "button button-secondary";
      editButton.type = "button";
      editButton.textContent = "Editar";
      editButton.addEventListener("click", () => beginEdit(movie));
      const deleteButton = document.createElement("button");
      deleteButton.className = "button button-secondary delete-button";
      deleteButton.type = "button";
      deleteButton.textContent = "Eliminar";
      deleteButton.addEventListener("click", () => deleteMovie(movie));
      actions.append(editButton, deleteButton);
      card.append(details, actions);
      movieList.append(card);
    }
  }

  function beginEdit(movie) {
    movieForm.elements.id.value = movie.id;
    movieForm.elements.title.value = movie.title;
    movieForm.elements.overview.value = movie.overview;
    movieForm.elements.year.value = movie.year;
    movieForm.elements.rating.value = movie.rating;
    movieForm.elements.category.value = movie.category;
    document.querySelector("#form-title").textContent = "Editar película";
    document.querySelector("#form-description").textContent =
      `Modifica los datos de ${movie.title}.`;
    document.querySelector("#save-movie").textContent = "Guardar cambios";
    cancelEditButton.classList.remove("hidden");
    document.querySelector("#movie-title").focus();
  }

  function resetMovieForm() {
    movieForm.reset();
    movieForm.elements.id.value = "";
    document.querySelector("#form-title").textContent = "Agregar película";
    document.querySelector("#form-description").textContent =
      "Completa los datos para guardar una nueva película.";
    document.querySelector("#save-movie").textContent = "Guardar película";
    cancelEditButton.classList.add("hidden");
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showLoginMessage("Verificando acceso…");
    try {
      const result = await request("/login", {
        method: "POST",
        body: JSON.stringify({
          email: loginForm.elements.email.value,
          password: loginForm.elements.password.value,
        }),
      });
      token = result.token;
      loginForm.reset();
      showLoginMessage("");
      setAuthenticated(true);
      await loadMovies();
    } catch (error) {
      showLoginMessage(error.message, true);
    }
  });

  movieForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = movieForm.elements.id.value;
    const movie = {
      title: movieForm.elements.title.value.trim(),
      overview: movieForm.elements.overview.value.trim(),
      year: Number(movieForm.elements.year.value),
      rating: Number(movieForm.elements.rating.value),
      category: movieForm.elements.category.value.trim(),
    };
    try {
      await request(id ? `/movies/${id}` : "/movies", {
        method: id ? "PUT" : "POST",
        body: JSON.stringify(movie),
      });
      resetMovieForm();
      await loadMovies();
      showMessage(id ? "Película actualizada correctamente." : "Película agregada correctamente.");
    } catch (error) {
      showMessage(error.message, true);
    }
  });

  async function deleteMovie(movie) {
    if (!window.confirm(`¿Eliminar "${movie.title}"? Esta acción no se puede deshacer.`)) return;
    try {
      await request(`/movies/${movie.id}`, { method: "DELETE" });
      await loadMovies();
      showMessage("Película eliminada correctamente.");
    } catch (error) {
      showMessage(error.message, true);
    }
  }

  document.querySelector("#filter-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const category = document.querySelector("#category-filter").value.trim();
    if (!category) {
      await loadMovies();
      return;
    }
    await loadMovies(category);
  });

  document.querySelector("#clear-filter").addEventListener("click", async () => {
    document.querySelector("#category-filter").value = "";
    await loadMovies();
  });

  cancelEditButton.addEventListener("click", resetMovieForm);

  logoutButton.addEventListener("click", () => {
    token = "";
    movies = [];
    movieList.replaceChildren();
    resetMovieForm();
    setAuthenticated(false);
    showMessage("Sesión cerrada.");
  });
})();
