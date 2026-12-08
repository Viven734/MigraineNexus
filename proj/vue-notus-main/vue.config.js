// vue.config.js
module.exports = {
  publicPath:"/",
  runtimeCompiler: true,
  lintOnSave: false,
  chainWebpack(config) {
    // Load the expression and graph bundles when their routes are opened.
    config.plugins.delete('prefetch');
  }
};
