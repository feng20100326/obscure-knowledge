$ErrorActionPreference = 'Stop'
# 把邮件授权码保存为用户级环境变量（明文只留在本机环境变量，不进仓库）
[Environment]::SetEnvironmentVariable('DY_MAIL_AUTH', 'sjmxwcioxqpvdica', 'User')
[Environment]::SetEnvironmentVariable('DY_MAIL_FROM', '2194421821@qq.com', 'User')
[Environment]::SetEnvironmentVariable('DY_MAIL_TO', '2194421821@qq.com', 'User')
Write-Output 'SAVED_USER_ENV'
