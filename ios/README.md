# HomeHub iPhone 原型

打开 `ios/HomeHub.xcodeproj`，选择共享方案 `HomeHub`。最低系统版本为 iOS 17。建议用 Xcode 26 或更新版本以及 iOS 26 体验原生 Liquid Glass。早期系统使用透明材质。

## 本机验证

在仓库根目录运行以下命令检查模拟器构建。

```sh
xcodebuild -project ios/HomeHub.xcodeproj -scheme HomeHub -configuration Debug -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build
```

## 真机调试

1. 在 Xcode 中登录 Apple 账户，连接并解锁 iPhone。按提示配对并开启开发者模式。
2. 选择 HomeHub 目标，在 Signing & Capabilities 中启用自动签名，选择付费 Apple Developer Program 团队。命令行构建也可通过 DEVELOPMENT_TEAM 和 PRODUCT_BUNDLE_IDENTIFIER 覆盖本机签名设置。
3. 选中自己的 iPhone，按 ⌘R。首次按住声波按钮时允许麦克风访问，授权完成后再按住一次。
4. 检查触觉反馈、全屏玻璃展开、底部声波随声音变化、松手后的气泡动画、数据页和深色模式。移到后台或松开后，麦克风应停止采样。

当前只从麦克风计算音量，不保存录音，不发送音频。转写、回复、客厅连接和设备数据均为演示。无需 API Key 或 T630。不要提交个人签名资料或证书。
