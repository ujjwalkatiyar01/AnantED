"""Thin seam. The real implementation lives behind the provider interface
(app/providers/*) so that MODEL_PROVIDER stays a config line. This module
exists to keep the seam named; import the provider via
app.providers.registry.get_provider() instead of adding logic here."""
