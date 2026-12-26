# boboxyun

> 自托管的云文件管理系统 · Self-hosted cloud file manager

官网 / Website: <https://boboxyun.is-a.dev>
仓库 / Repository: <https://github.com/subo19970403/boboxyun>

---

## 状态 · Status

🚧 **早期开发中 / Early development**

目前还没有可运行的版本。规划中的能力见下方，实现进度会更新在这份 README 里。

---

## 计划中的功能 · Planned features

| 能力 | 说明 |
|---|---|
| 分片上传 / 断点续传 | Resumable large-file uploads |
| 外链分享 | 有效期 + 访问密码，可随时撤销 |
| 多用户与权限 | 目录级权限，适合小团队自建 |
| 可插拔存储后端 | 本地磁盘 / S3 兼容对象存储 |
| 一键部署 | Docker，单文件配置即可启动 |
| 默认 HTTPS | 文件传输全程加密 |

---

## 为什么做这个 · Why

商业云盘的问题：

- **配额和限速由别人说了算**，随时可能调整
- **文件不在你手里** —— 停服、封号、涨价都不是你能控制的
- **隐私边界模糊**，企业数据尤其敏感

boboxyun 的思路很简单：**代码给你，文件留给自己。** 一台服务器、一个域名，就能拥有一套自己的文件管理系统。

---

## 路线图 · Roadmap

- [ ] 核心 API：上传 / 下载 / 列表 / 删除
- [ ] 分片上传与断点续传
- [ ] 外链分享（有效期、密码）
- [ ] 多用户与权限
- [ ] S3 兼容存储后端
- [ ] Docker 镜像 + 一键部署脚本
- [ ] 文档站与在线演示

---

## 参与 · Contributing

项目尚未开源发布，欢迎先 Star 关注。发布后欢迎提 Issue / PR。

---

## 许可 · License

待定（TBD）。
