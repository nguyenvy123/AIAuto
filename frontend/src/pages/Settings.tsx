// frontend/src/pages/Settings.tsx
export function Settings() {
  return (
    <div className="max-w-lg">
      <h1 className="text-2xl font-bold mb-4">Settings</h1>
      <div className="bg-yellow-50 border border-yellow-200 rounded p-3 text-sm text-yellow-800 mb-4">
        Cấu hình được quản lý qua file <code>.env</code> ở thư mục gốc. Restart backend sau khi thay đổi.
      </div>
      <div className="space-y-2 text-sm">
        {[
          ["ANTHROPIC_API_KEY", "Claude API key"],
          ["JIRA_URL", "Jira instance URL (vd: https://company.atlassian.net)"],
          ["JIRA_USER_EMAIL", "Email tài khoản Jira"],
          ["JIRA_API_TOKEN", "Jira API token"],
          ["JIRA_PROJECT_KEY", "Jira project key (vd: PROJ)"],
        ].map(([key, desc]) => (
          <div key={key} className="border rounded p-2">
            <code className="font-mono text-xs text-blue-700">{key}</code>
            <p className="text-gray-500 text-xs">{desc}</p>
          </div>
        ))}
      </div>
      <h2 className="text-lg font-semibold mt-6 mb-2">Appium Requirements</h2>
      <ul className="text-sm text-gray-600 list-disc pl-4 space-y-1">
        <li>Appium Server chạy tại <code>http://localhost:4723</code></li>
        <li>Android Emulator hoặc iOS Simulator đang chạy</li>
        <li>Game đã cài trên emulator với accessibility labels</li>
        <li>Appium UiAutomator2 driver (Android) hoặc XCUITest driver (iOS)</li>
      </ul>
    </div>
  );
}
