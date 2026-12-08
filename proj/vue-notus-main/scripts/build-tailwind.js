// 替代 `tailwind build` CLI（旧版 CLI 在 Node 17+ 下因 postcss 导出问题无法运行）
// 用法：node scripts/build-tailwind.js
const fs = require("fs");
const path = require("path");
const Module = require("module");

// tailwindcss 2.0.4 内部使用它自带的嵌套 postcss（8.2.8）。
// 必须让所有 require('postcss') / require('postcss/lib/node') 都解析到同一份嵌套 postcss，
// 否则不同版本的 postcss AST 混用会生成损坏的 CSS（出现 `type: comment` 等调试文本）。
const tailwindPkgDir = path.dirname(fs.realpathSync(require.resolve("tailwindcss/package.json")));
// 嵌套 postcss 位于 tailwindcss 的同级目录（.store 布局），从其父目录开始解析
const nestedPostcss = require.resolve("postcss", { paths: [path.dirname(tailwindPkgDir)] });
// tailwindcss 内部 require('postcss/lib/node') 用于 instanceof 判断，必须指向同一份
// 嵌套 postcss 的 lib/node.js（直接返回文件路径可绕过 package.json exports 限制）。
// 若重定向到主入口，instanceof 会失效，节点被当作普通对象序列化，生成损坏的 CSS。
const nestedPostcssNode = path.join(path.dirname(nestedPostcss), "node.js");

const origResolveFilename = Module._resolveFilename;
Module._resolveFilename = function (request, ...args) {
  if (request === "postcss") {
    return nestedPostcss;
  }
  if (request === "postcss/lib/node") {
    return nestedPostcssNode;
  }
  return origResolveFilename.call(this, request, ...args);
};

const postcss = require("postcss");
const tailwindcss = require("tailwindcss");
const autoprefixer = require("autoprefixer");

const root = path.resolve(__dirname, "..");
const from = path.join(root, "src/assets/styles/index.css");
const to = path.join(root, "src/assets/styles/tailwind.css");

postcss([
  tailwindcss(path.join(root, "tailwind.config.js")),
  autoprefixer,
])
  .process(fs.readFileSync(from, "utf8"), { from, to })
  .then((result) => {
    fs.writeFileSync(to, result.css);
    console.log(`tailwind.css rebuilt: ${(result.css.length / 1024).toFixed(1)} KiB`);
  })
  .catch((err) => {
    console.error(err);
    process.exit(1);
  });
