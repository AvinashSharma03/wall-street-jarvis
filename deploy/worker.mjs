// Static host for the weekly screen: serve the files in site/ as they are.
export default {
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },
};
