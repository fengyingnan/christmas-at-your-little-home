# Christmas at Your Little Home

一个用 React、TypeScript、Vite 和 Three.js 制作的圣诞互动小屋。玩家探索房间、回答问题、获得铃铛并装饰圣诞树，最后可以阅读信件并留言。

## 本地运行

```sh
npm ci
npm run dev
```

生产版预览与检查

```sh
npm run build
npm run check:build
npm test
npm run preview
```

预览地址使用 `/christmas-at-your-little-home/` 路径。留言服务沿用项目原有的 Supabase 构建环境变量，见 `.env.example`。离线测试使用模拟请求，不会写入线上留言表。

## 加载流程

欢迎页先显示本地 WebP 图片和文字。进入页面约 1.8 秒后，浏览器在允许时后台预取游戏代码与房间模型。启用省流量或处于慢速 2G 网络时，点击进入后才开始预取。模型下载显示真实字节进度，解析和上传阶段显示文字提示。失败后可以重试。

游戏代码按需引入。铃铛与信封模型在需要显示时加载。欢迎页提供流畅模式，可降低渲染分辨率和雪粒数量。

## 模型维护

运行版模型在 `src/assets/room-web.glb` 和 `src/assets/explore-web.glb`。房间采用 Meshopt 和 WebP，贴图最大边长为 1024。原始模型保留在 `public/models`，构建时不会发布房间原件和探索按钮原件。

需要更新模型时，先准备 `public/models/room.glb` 和 `public/models/SM_Explore_web.glb`，再执行

```sh
npm run optimize:models
npm run build
npm run check:build
```

更新后应检查场景外观、交互锚点、碰撞和移动。房间模型中的节点名称由游戏使用，请保留。

房间原件 `public/models/room.glb` 已被 Git 忽略，新的工作副本需要从建模源文件重新导出或手动复制原件后才能重新优化。正常运行和构建只需要已生成的运行版模型。

## GitHub Pages 部署

`vite.config.ts` 已配置项目路径 `/christmas-at-your-little-home/`。构建会为资源生成内容哈希，HTML 引用当前版本。GitHub Pages 的响应缓存时间由平台管理。

沿用现有 `gh-pages` 发布流程，执行 `npm ci` 和 `npm run build`，再将 `dist` 内的文件发布到 `gh-pages` 分支根目录。构建时沿用现有留言服务环境变量。更新后打开原有 Pages 链接检查欢迎页和场景。

若使用 GitHub Pages 的其他仓库路径，需要同步调整 Vite 的 `base` 和 `scripts/check-build.mjs` 中的路径。
