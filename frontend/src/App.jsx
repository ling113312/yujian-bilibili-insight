import { useEffect, useMemo, useState } from 'react'
import {
  Alert,
  App as AntApp,
  Avatar,
  Button,
  Card,
  Col,
  Collapse,
  DatePicker,
  Descriptions,
  Divider,
  Empty,
  Flex,
  Form,
  Image,
  Input,
  InputNumber,
  List,
  Progress,
  Row,
  Select,
  Skeleton,
  Space,
  Statistic,
  Switch,
  Table,
  Tabs,
  Tag,
  Timeline,
  Typography,
} from 'antd'
import {
  ApiOutlined,
  BarChartOutlined,
  BulbOutlined,
  ClockCircleOutlined,
  CloudDownloadOutlined,
  CommentOutlined,
  CrownOutlined,
  FireOutlined,
  FrownOutlined,
  GiftOutlined,
  LinkOutlined,
  MehOutlined,
  MessageOutlined,
  MobileOutlined,
  PlayCircleOutlined,
  ReloadOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SearchOutlined,
  SendOutlined,
  SettingOutlined,
  SmileOutlined,
  TeamOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { api, exportUrl } from './api'

const { Text, Title, Paragraph, Link } = Typography

const SENTIMENT = {
  正面: { color: 'success', stroke: '#52c41a' },
  中性: { color: 'gold', stroke: '#faad14' },
  负面: { color: 'error', stroke: '#ff4d4f' },
}

const fmtNum = (n) => {
  const value = Number(n || 0)
  if (value >= 100000000) return `${(value / 100000000).toFixed(1)}亿`
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`
  return String(value)
}

const fmtDate = (value) => (value ? dayjs(value).format('MM-DD HH:mm') : '刚刚')

const alertType = (kind) => (kind === 'err' ? 'error' : kind === 'warn' ? 'warning' : 'success')

function StatusAlert({ status, kind }) {
  if (!status) return null
  return (
    <Alert
      className="yj-status"
      type={alertType(kind)}
      showIcon
      message={status}
    />
  )
}

function StatCard({ title, value, suffix, icon, color = '#fb7299', precision }) {
  return (
    <Card className="yj-stat-card" size="small">
      <Statistic
        title={
          <Space size={4}>
            <span style={{ color }}>{icon}</span>
            {title}
          </Space>
        }
        value={value}
        suffix={suffix}
        precision={precision}
      />
    </Card>
  )
}

function SentimentCard({ overall, total }) {
  const pct = (key) => (total ? Math.round(((overall[key] || 0) / total) * 100) : 0)
  return (
    <Card title="情绪温度计" className="yj-card">
      <Row gutter={[4, 8]} justify="space-around" align="middle">
        {Object.keys(SENTIMENT).map((key) => (
          <Col span={8} key={key} className="yj-center">
            <Progress
              type="circle"
              size={78}
              percent={pct(key)}
              strokeColor={SENTIMENT[key].stroke}
              format={(value) => `${value}%`}
            />
            <div className="yj-metric-label">
              {key} · {overall[key] || 0}
            </div>
          </Col>
        ))}
      </Row>
      <Divider />
      <Text type="secondary">
        共分析 {total} 条有效评论。负面占比越高，越需要优先处理。
      </Text>
    </Card>
  )
}

function AspectCard({ aspects }) {
  const rows = useMemo(
    () =>
      Object.entries(aspects || {})
        .filter(([, value]) => value.total > 0)
        .sort((a, b) => b[1].total - a[1].total),
    [aspects],
  )
  if (!rows.length) return null
  return (
    <Card title="方面口碑" className="yj-card">
      {rows.map(([name, value]) => {
        const percent = Math.round((value.neg_ratio || 0) * 100)
        return (
          <div key={name} className="yj-aspect">
            <Flex justify="space-between" align="center">
              <Text strong>{name}</Text>
              <Text type="secondary">
                {value.total} 条 · 负面 {percent}%
              </Text>
            </Flex>
            <Progress
              percent={percent}
              showInfo={false}
              strokeColor={percent >= 33 ? '#ff4d4f' : '#fb7299'}
            />
          </div>
        )
      })}
    </Card>
  )
}

function InsightCard({ analysis }) {
  const insights = analysis?.insights || {}
  return (
    <Card title="运营洞察" className="yj-card">
      {insights.summary && <Alert type="info" showIcon message={insights.summary} />}
      {!!insights.themes?.length && (
        <>
          <Divider orientation="left">重点主题</Divider>
          <List
            size="small"
            dataSource={insights.themes}
            renderItem={(item) => (
              <List.Item>
                <Space align="start">
                  <Tag color="volcano">{item.theme}</Tag>
                  <Text>{item.evidence || `命中 ${item.count} 条负面评论`}</Text>
                </Space>
              </List.Item>
            )}
          />
        </>
      )}
      {!!insights.suggestions?.length && (
        <>
          <Divider orientation="left">行动建议</Divider>
          <List
            size="small"
            dataSource={insights.suggestions}
            renderItem={(item) => (
              <List.Item>
                <Space align="start">
                  <BulbOutlined style={{ color: '#faad14', marginTop: 4 }} />
                  <Text>{item}</Text>
                </Space>
              </List.Item>
            )}
          />
        </>
      )}
      {!!insights.topics?.length && (
        <>
          <Divider orientation="left">下期选题</Divider>
          <Space wrap>
            {insights.topics.map((item) => (
              <Tag key={item} color="blue">
                {item}
              </Tag>
            ))}
          </Space>
        </>
      )}
    </Card>
  )
}

function CommentsTable({ comments }) {
  const columns = [
    {
      title: '评论',
      dataIndex: 'text',
      key: 'text',
      width: 300,
      render: (value) => (
        <Paragraph ellipsis={{ rows: 2 }} style={{ marginBottom: 0 }}>
          {value}
        </Paragraph>
      ),
    },
    {
      title: '情绪',
      dataIndex: 'sentiment',
      key: 'sentiment',
      width: 70,
      render: (value) => (
        <Tag color={SENTIMENT[value]?.color || 'default'}>{value || '中性'}</Tag>
      ),
    },
    {
      title: '方面',
      dataIndex: 'aspects',
      key: 'aspects',
      width: 130,
      render: (value) => (value || []).map((item) => <Tag key={item}>{item}</Tag>),
    },
    {
      title: '点赞',
      dataIndex: 'like',
      key: 'like',
      width: 60,
      align: 'right',
      render: (value) => fmtNum(value),
    },
  ]
  if (!comments?.length) return null
  return (
    <Card title="评论明细" className="yj-card">
      <Table
        rowKey={(row, index) => row.rpid || `${row.text}-${index}`}
        size="small"
        columns={columns}
        dataSource={comments}
        pagination={{ pageSize: 5, hideOnSinglePage: true, showSizeChanger: false }}
        scroll={{ x: 580 }}
      />
    </Card>
  )
}

function ChatCard({ chat, busy, onChat }) {
  const [value, setValue] = useState('')
  const submit = async () => {
    const question = value.trim()
    if (!question || busy) return
    setValue('')
    await onChat(question)
  }
  return (
    <Card
      title={
        <Space>
          <RobotOutlined style={{ color: '#00a1d6' }} />
          继续追问
        </Space>
      }
      className="yj-card"
    >
      {chat?.q && (
        <div className="yj-chat">
          <Tag color="blue">你问</Tag>
          <Text>{chat.q}</Text>
          <Divider />
          <Tag color="magenta">舆见</Tag>
          <Paragraph className="yj-chat-answer">{chat.a}</Paragraph>
        </div>
      )}
      <Space.Compact block>
        <Input
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onPressEnter={submit}
          placeholder="例如：下期最该改什么？"
          size="large"
        />
        <Button
          type="primary"
          size="large"
          icon={<SendOutlined />}
          loading={busy}
          onClick={submit}
        >
          发送
        </Button>
      </Space.Compact>
    </Card>
  )
}

function InsightPage({ model, busy, onAnalyze, onChat }) {
  const [form] = Form.useForm()
  const analysis = model.analysis
  const meta = model.meta || {}
  const total = analysis?.total || 0
  const overall = analysis?.overall || {}
  const risk = analysis?.risk

  useEffect(() => {
    form.setFieldsValue({
      bvid: model.cfg?.bvid || '',
      engine: model.cfg?.engine || 'llm',
    })
  }, [form, model.cfg])

  return (
    <div className="yj-page">
      <Card className="yj-hero-card">
        <Tag color="magenta">B站评论区洞察</Tag>
        <Title level={3}>先看懂评论区，再做下一期</Title>
        <Paragraph>
          抓取评论、识别情绪与方面口碑，给出风险、回复话术和下期选题。
          没配置大模型也能先用规则引擎体验。
        </Paragraph>
        <Form
          form={form}
          layout="vertical"
          onFinish={onAnalyze}
          initialValues={{ demo: false, sub: true, engine: 'llm', pages: 3 }}
        >
          <Form.Item
            name="bvid"
            label="视频链接 / BV号 / 动态链接"
          >
            <Input
              size="large"
              prefix={<LinkOutlined />}
              placeholder="例如 BV1xx411c7mD 或 https://www.bilibili.com/video/..."
            />
          </Form.Item>
          <Flex justify="space-between" align="center" className="yj-form-switch">
            <Space size={6}>
              <Form.Item name="demo" valuePropName="checked" noStyle>
                <Switch size="small" />
              </Form.Item>
              <Text>使用内置示例数据</Text>
            </Space>
            <Text type="secondary">无需登录，适合先看效果</Text>
          </Flex>
          <Form.Item label="分析引擎" name="engine">
            <Select
              size="large"
              options={[
                { value: 'llm', label: '大模型优先，失败自动规则兜底' },
                { value: 'rule', label: '仅规则引擎（最快，不调用大模型）' },
              ]}
            />
          </Form.Item>
          <Collapse
            ghost
            className="yj-collapse"
            items={[
              {
                key: 'advanced',
                label: '高级设置：采集页数、Cookie、大模型',
                children: (
                  <>
                    <Form.Item label="采集页数" name="pages">
                      <InputNumber min={1} max={20} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item label="B站 Cookie（可选）" name="cookie">
                      <Input.TextArea
                        rows={2}
                        placeholder="评论区关闭或遇到风控时填写；仅保存在当前进程内"
                      />
                    </Form.Item>
                    <Form.Item label="大模型 API Key（可选）" name="apikey">
                      <Input.Password placeholder="已保存时留空；也可在设置页配置" />
                    </Form.Item>
                    <Form.Item label="API Base" name="base">
                      <Input placeholder="例如 https://api.openai.com/v1" />
                    </Form.Item>
                    <Form.Item label="模型名称" name="model">
                      <Input placeholder="例如 gpt-4o-mini" />
                    </Form.Item>
                  </>
                ),
              },
            ]}
          />
          <Button
            type="primary"
            htmlType="submit"
            size="large"
            block
            icon={<ThunderboltOutlined />}
            loading={busy === 'analyze'}
          >
            开始分析
          </Button>
        </Form>
      </Card>

      <StatusAlert status={model.status} kind={model.status_kind} />

      {!analysis ? (
        <Card className="yj-card">
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="粘贴一条 B站视频，或打开示例数据开始"
          />
        </Card>
      ) : (
        <>
          <Row gutter={[10, 10]}>
            <Col span={12}>
              <StatCard title="有效评论" value={total} icon={<MessageOutlined />} />
            </Col>
            <Col span={12}>
              <StatCard
                title="正面占比"
                value={total ? Math.round(((overall.正面 || 0) / total) * 100) : 0}
                suffix="%"
                icon={<SmileOutlined />}
                color="#52c41a"
              />
            </Col>
            <Col span={12}>
              <StatCard
                title="负面占比"
                value={total ? Math.round(((overall.负面 || 0) / total) * 100) : 0}
                suffix="%"
                icon={<FrownOutlined />}
                color="#ff4d4f"
              />
            </Col>
            <Col span={12}>
              <StatCard
                title="风险等级"
                value={risk?.level || '低'}
                icon={<SafetyCertificateOutlined />}
                color={risk?.level === '高' ? '#ff4d4f' : '#faad14'}
              />
            </Col>
          </Row>

          <Card className="yj-card" size="small">
            <Flex justify="space-between" align="center">
              <div>
                <Text type="secondary">正在分析</Text>
                <Title level={5} ellipsis style={{ margin: 0 }}>
                  {meta.title || '未命名视频'}
                </Title>
              </div>
              <Tag color={analysis.used_llm ? 'magenta' : 'default'}>
                {analysis.used_llm ? '大模型分析' : '规则分析'}
              </Tag>
            </Flex>
          </Card>

          <SentimentCard overall={overall} total={total} />
          <AspectCard aspects={analysis.aspects} />
          <InsightCard analysis={analysis} />
          <CommentsTable comments={model.comments} />
          <ChatCard chat={model.chat} busy={busy === 'chat'} onChat={onChat} />

          <Card title="带走这份报告" className="yj-card">
            <Space wrap>
              <Button icon={<CloudDownloadOutlined />} href={exportUrl('/export.md')}>
                Markdown 报告
              </Button>
              <Button icon={<CloudDownloadOutlined />} href={exportUrl('/export.csv')}>
                评论 CSV
              </Button>
            </Space>
          </Card>
        </>
      )}
    </div>
  )
}

function VideoCover({ video }) {
  const src = video?.pic ? (video.pic.startsWith('//') ? `https:${video.pic}` : video.pic) : ''
  if (!src) {
    return <Avatar size={54} shape="square" icon={<PlayCircleOutlined />} />
  }
  return (
    <Image
      width={96}
      height={54}
      src={src}
      style={{ objectFit: 'cover', borderRadius: 8 }}
      fallback="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='54'%3E%3Crect width='96' height='54' fill='%23f0f0f0'/%3E%3C/svg%3E"
    />
  )
}

function HeatTag({ level, heat }) {
  const color = level === '爆' ? 'error' : level === '热' ? 'volcano' : 'gold'
  return (
    <Tag color={color}>
      {level || '新'} · {heat}/100
    </Tag>
  )
}

function HotPage({ model, hotWords, busy, onHotspot, onRandom, onAnalyze }) {
  const [form] = Form.useForm()
  const hot = model.hot
  const pick = model.hot_pick

  const sendToInsight = (video) => {
    if (!video?.bvid) return
    onAnalyze({
      bvid: video.bvid,
      demo: hot?.source === 'demo',
      engine: 'llm',
      sub: true,
      pages: 3,
    })
  }

  useEffect(() => {
    if (!hot) return
    form.setFieldsValue({
      keyword: hot.keyword || '',
      range:
        hot.begin && hot.end
          ? [dayjs(hot.begin), dayjs(hot.end)]
          : undefined,
    })
  }, [form, hot])

  const pickWord = (keyword) => {
    form.setFieldsValue({ keyword })
  }

  return (
    <div className="yj-page">
      <Card className="yj-hero-card yj-hot-hero">
        <Tag color="cyan">热点百宝箱</Tag>
        <Title level={3}>谁在火，为什么火？</Title>
        <Paragraph>
          搜明星、事件或关键词，锁定时间窗内最热视频、UP主擂台与事件时间线。
          实时失败会自动切演示数据，不伪造历史热度。
        </Paragraph>
        <Space wrap className="yj-word-cloud">
          {hotWords.slice(0, 8).map((word) => (
            <Tag
              key={word.keyword}
              color={word.rank <= 3 ? 'magenta' : 'blue'}
              onClick={() => pickWord(word.keyword)}
              className="yj-word"
            >
              #{word.keyword}
            </Tag>
          ))}
        </Space>
      </Card>

      <Card title="搜索热点" className="yj-card">
        <Form
          form={form}
          layout="vertical"
          onFinish={(values) =>
            onHotspot({
              keyword: values.keyword,
              begin: values.range?.[0]?.format('YYYY-MM-DD') || '',
              end: values.range?.[1]?.format('YYYY-MM-DD') || '',
              pages: values.pages || 2,
              order: values.order || 'click',
              cookie: values.cookie || '',
              demo: values.demo ? '1' : '0',
            })
          }
          initialValues={{ pages: 2, order: 'click', demo: false }}
        >
          <Form.Item
            name="keyword"
            label="明星 / 事件 / 关键词"
            rules={[{ required: true, message: '请输入关键词' }]}
          >
            <Input
              size="large"
              prefix={<SearchOutlined />}
              placeholder="例如：周杰伦、某发布会、某综艺"
            />
          </Form.Item>
          <Form.Item label="时间窗（可选）" name="range">
            <DatePicker.RangePicker
              size="large"
              style={{ width: '100%' }}
              allowClear
              placeholder={['开始日期', '结束日期']}
            />
          </Form.Item>
          <Row gutter={10}>
            <Col span={12}>
              <Form.Item label="搜索页数" name="pages">
                <InputNumber min={1} max={5} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="排序" name="order">
                <Select
                  size="large"
                  options={[
                    { value: 'click', label: '播放最多' },
                    { value: 'pubdate', label: '最新发布' },
                    { value: 'dm', label: '弹幕最多' },
                    { value: 'stow', label: '收藏最多' },
                  ]}
                />
              </Form.Item>
            </Col>
          </Row>
          <Flex justify="space-between" align="center" className="yj-form-switch">
            <Space size={6}>
              <Form.Item name="demo" valuePropName="checked" noStyle>
                <Switch size="small" />
              </Form.Item>
              <Text>使用演示数据</Text>
            </Space>
            <Text type="secondary">离线也能看完整效果</Text>
          </Flex>
          <Collapse
            ghost
            items={[
              {
                key: 'cookie',
                label: '遇到风控？填写搜索 Cookie',
                children: (
                  <Form.Item name="cookie">
                    <Input.TextArea
                      rows={2}
                      placeholder="SESSDATA=...; bili_jct=...; buvid3=..."
                    />
                  </Form.Item>
                ),
              },
            ]}
          />
          <Space wrap style={{ marginTop: 8 }}>
            <Button
              type="primary"
              htmlType="submit"
              size="large"
              icon={<SearchOutlined />}
              loading={busy === 'hotspot'}
            >
              搜索并生成战报
            </Button>
            <Button
              size="large"
              icon={<GiftOutlined />}
              onClick={onRandom}
              disabled={!hot}
              loading={busy === 'random'}
            >
              热点盲盒
            </Button>
          </Space>
        </Form>
      </Card>

      <StatusAlert status={model.hot_status} kind={model.hot_status_kind} />
      {hot?.notice && <Alert type="warning" showIcon message={hot.notice} />}

      {!hot ? (
        <Card className="yj-card">
          <Empty description="搜一个关键词，看看谁在 B站火" />
        </Card>
      ) : (
        <>
          <Row gutter={[10, 10]}>
            <StatCard title="相关视频" value={hot.stats?.count || 0} icon={<PlayCircleOutlined />} />
            <StatCard
              title="总播放"
              value={fmtNum(hot.stats?.total_play)}
              icon={<FireOutlined />}
            />
            <StatCard
              title="平均热度"
              value={hot.stats?.avg_heat || 0}
              suffix="/100"
              icon={<BarChartOutlined />}
              color="#00a1d6"
            />
            <StatCard
              title="最强 UP主"
              value={hot.stats?.top_author || '暂无'}
              icon={<CrownOutlined />}
              color="#faad14"
            />
          </Row>

          {pick && (
            <Card className="yj-card yj-pick-card">
              <Space align="start">
                <GiftOutlined style={{ fontSize: 26, color: '#fb7299' }} />
                <div>
                  <Text type="secondary">热点盲盒</Text>
                  <Title level={5} style={{ margin: '2px 0' }}>
                    {pick.title}
                  </Title>
                  <Space wrap>
                    <Tag color="magenta">{pick.author}</Tag>
                    <HeatTag level={pick.heat_level} heat={pick.heat} />
                    <Link href={pick.url} target="_blank">
                      打开视频
                    </Link>
                    <Button
                      size="small"
                      type="primary"
                      icon={<ThunderboltOutlined />}
                      loading={busy === 'analyze'}
                      onClick={() => sendToInsight(pick)}
                    >
                      送回评论分析
                    </Button>
                  </Space>
                </div>
              </Space>
            </Card>
          )}

          {hot.stats?.top_video && (
            <Card title="时间窗内最热视频" className="yj-card">
              <Flex gap={12} align="start">
                <VideoCover video={hot.stats.top_video} />
                <div style={{ minWidth: 0 }}>
                  <Paragraph strong ellipsis={{ rows: 2 }} style={{ marginBottom: 6 }}>
                    {hot.stats.top_video.title}
                  </Paragraph>
                  <Space wrap>
                    <Text type="secondary">{hot.stats.top_video.author}</Text>
                    <HeatTag
                      level={hot.stats.top_video.heat_level}
                      heat={hot.stats.top_video.heat}
                    />
                    <Text type="secondary">播放 {fmtNum(hot.stats.top_video.play)}</Text>
                  </Space>
                  <Button
                    size="small"
                    type="primary"
                    icon={<ThunderboltOutlined />}
                    loading={busy === 'analyze'}
                    onClick={() => sendToInsight(hot.stats.top_video)}
                    style={{ marginTop: 8 }}
                  >
                    送回评论分析
                  </Button>
                </div>
              </Flex>
            </Card>
          )}

          <Card title="热门视频 Top 10" className="yj-card">
            <List
              dataSource={hot.videos?.slice(0, 10)}
              renderItem={(video, index) => (
                <List.Item>
                  <Flex gap={10} align="center" style={{ width: '100%' }}>
                    <Tag color={index < 3 ? 'magenta' : 'default'}>#{index + 1}</Tag>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <Paragraph strong ellipsis={{ rows: 1 }} style={{ margin: 0 }}>
                        {video.title}
                      </Paragraph>
                      <Text type="secondary">
                        {video.author} · 播放 {fmtNum(video.play)} · {video.pub_date}
                      </Text>
                    </div>
                    <HeatTag level={video.heat_level} heat={video.heat} />
                  </Flex>
                </List.Item>
              )}
            />
          </Card>

          <Row gutter={[10, 10]}>
            <Col xs={24} md={12}>
              <Card title="UP主擂台" className="yj-card">
                <List
                  size="small"
                  dataSource={hot.authors}
                  renderItem={(author, index) => (
                    <List.Item>
                      <Space>
                        <Tag color={index === 0 ? 'gold' : 'default'}>{index + 1}</Tag>
                        <Text>{author.author}</Text>
                      </Space>
                      <Text type="secondary">
                        {author.count} 条 · 热度 {author.heat}
                      </Text>
                    </List.Item>
                  )}
                />
              </Card>
            </Col>
            <Col xs={24} md={12}>
              <Card title="事件时间线" className="yj-card">
                <Timeline
                  items={(hot.timeline || []).map((day) => ({
                    color: 'magenta',
                    children: (
                      <>
                        <Text strong>{day.date}</Text>
                        <Text type="secondary"> · {day.count} 条</Text>
                        {day.items?.slice(0, 2).map((item) => (
                          <div key={item.bvid}>
                            <Text ellipsis style={{ maxWidth: 240 }}>
                              {item.title}
                            </Text>
                          </div>
                        ))}
                      </>
                    ),
                  }))}
                />
              </Card>
            </Col>
          </Row>

          <Card title="导出与数据说明" className="yj-card">
            <Space wrap>
              <Button
                icon={<CloudDownloadOutlined />}
                href={exportUrl('/export.hot.md')}
              >
                下载热点战报
              </Button>
              <Tag color={hot.source === 'live' ? 'green' : 'default'}>
                {hot.source === 'live' ? 'B站实时搜索' : '演示数据'}
              </Tag>
              <Text type="secondary">生成于 {hot.generated_at}</Text>
            </Space>
          </Card>
        </>
      )}
    </div>
  )
}

function SettingsPage({ model, busy, onSaveConfig }) {
  const [form] = Form.useForm()
  const cfg = model.cfg || {}

  useEffect(() => {
    form.setFieldsValue({
      base: cfg.base || '',
      model: cfg.model || '',
      engine: cfg.engine || 'llm',
      apikey: '',
      cookie: '',
    })
  }, [form, cfg])

  return (
    <div className="yj-page">
      <Card className="yj-hero-card">
        <Tag color="geekblue">设置与隐私</Tag>
        <Title level={3}>把分析能力接上你的模型</Title>
        <Paragraph>
          不填 API Key 也能用规则引擎；Key 只保存在当前 Python 进程内，不写入前端。
        </Paragraph>
      </Card>

      <Card title="大模型配置" className="yj-card">
        <Form form={form} layout="vertical" onFinish={onSaveConfig}>
          <Form.Item label="API Key" name="apikey">
            <Input.Password
              placeholder={cfg.has_key ? '已保存，留空表示不修改' : 'sk-...'}
            />
          </Form.Item>
          <Form.Item label="API Base" name="base">
            <Input placeholder="https://api.openai.com/v1" />
          </Form.Item>
          <Form.Item label="模型名称" name="model">
            <Input placeholder="gpt-4o-mini / deepseek-chat ..." />
          </Form.Item>
          <Form.Item label="默认引擎" name="engine">
            <Select
              options={[
                { value: 'llm', label: '大模型优先，失败自动规则兜底' },
                { value: 'rule', label: '仅规则引擎' },
              ]}
            />
          </Form.Item>
          <Form.Item label="B站 Cookie（可选）" name="cookie">
            <Input.TextArea rows={3} placeholder="SESSDATA=...; bili_jct=...; buvid3=..." />
          </Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            size="large"
            block
            icon={<SafetyCertificateOutlined />}
            loading={busy === 'settings'}
          >
            保存到当前运行实例
          </Button>
        </Form>
      </Card>

      <Card title="运行状态" className="yj-card">
        <Descriptions
          column={1}
          size="small"
          items={[
            {
              key: 'llm',
              label: '大模型 Key',
              children: cfg.has_key ? <Tag color="success">已配置</Tag> : <Tag>未配置</Tag>,
            },
            {
              key: 'cookie',
              label: 'B站 Cookie',
              children: cfg.has_cookie ? <Tag color="success">已保存</Tag> : <Tag>未保存</Tag>,
            },
            {
              key: 'time',
              label: '服务端时间',
              children: model.server_time || '-',
            },
          ]}
        />
      </Card>

      <Card title="关于这个版本" className="yj-card">
        <Paragraph>
          H5 前端使用 <Link href="https://github.com/ant-design/ant-design" target="_blank">Ant Design</Link>{' '}
          ｜移动端优先，微信小程序通过 <Text code>web-view</Text> 加载。
        </Paragraph>
        <Alert
          type="info"
          showIcon
          icon={<MobileOutlined />}
          message="小程序说明"
          description="web-view 需要 HTTPS 业务域名并在微信公众平台配置白名单；开发阶段可在微信开发者工具中关闭域名校验。"
        />
      </Card>
    </div>
  )
}

export default function App() {
  const [model, setModel] = useState({
    analysis: null,
    comments: [],
    hot: null,
    hot_pick: null,
    cfg: {},
    status: '',
    hot_status: '',
  })
  const [hotWords, setHotWords] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [busy, setBusy] = useState('')
  const [tab, setTab] = useState(() => {
    const requested = new URLSearchParams(window.location.search).get('tab')
    return ['insight', 'hotspot', 'settings'].includes(requested) ? requested : 'insight'
  })
  const { message } = AntApp.useApp()

  useEffect(() => {
    let alive = true
    async function load() {
      try {
        const [state, words] = await Promise.all([api.state(), api.hotWords()])
        if (!alive) return
        setModel((prev) => ({ ...prev, ...state }))
        setHotWords(words.words || [])
      } catch (error) {
        if (alive) setLoadError(error.message)
      } finally {
        if (alive) setLoading(false)
      }
    }
    load()
    return () => {
      alive = false
    }
  }, [])

  const handleAnalyze = async (values) => {
    setBusy('analyze')
    try {
      const next = await api.analyze({
        ...values,
        demo: values.demo ? '1' : '0',
        sub: values.sub === false ? '0' : '1',
      })
      setModel(next)
      setTab('insight')
      if (next.status_kind === 'err') message.error(next.status)
      else message.success('分析完成')
    } catch (error) {
      message.error(error.message)
    } finally {
      setBusy('')
    }
  }

  const handleHotspot = async (values) => {
    setBusy('hotspot')
    try {
      const next = await api.hotspot(values)
      setModel(next)
      setTab('hotspot')
      if (next.hot_status_kind === 'err') message.error(next.hot_status)
      else message.success('热点战报已生成')
    } catch (error) {
      message.error(error.message)
    } finally {
      setBusy('')
    }
  }

  const handleRandom = async () => {
    setBusy('random')
    try {
      const next = await api.randomHot()
      setModel(next)
      setTab('hotspot')
      message.success('已抽出一个热点盲盒')
    } catch (error) {
      message.error(error.message)
    } finally {
      setBusy('')
    }
  }

  const handleChat = async (q) => {
    setBusy('chat')
    try {
      const result = await api.chat(q)
      setModel((prev) => ({ ...prev, chat: { q, a: result.answer } }))
    } catch (error) {
      message.error(error.message)
    } finally {
      setBusy('')
    }
  }

  const handleSaveConfig = async (values) => {
    setBusy('settings')
    try {
      const result = await api.config(values)
      setModel((prev) => ({ ...prev, cfg: result.cfg }))
      message.success('配置已保存到当前运行实例')
    } catch (error) {
      message.error(error.message)
    } finally {
      setBusy('')
    }
  }

  const items = [
    {
      key: 'insight',
      label: (
        <span>
          <CommentOutlined /> 评论洞察
        </span>
      ),
      children: (
        <InsightPage
          model={model}
          busy={busy}
          onAnalyze={handleAnalyze}
          onChat={handleChat}
        />
      ),
    },
    {
      key: 'hotspot',
      label: (
        <span>
          <FireOutlined /> 热点百宝箱
        </span>
      ),
      children: (
        <HotPage
          model={model}
          hotWords={hotWords}
          busy={busy}
          onHotspot={handleHotspot}
          onRandom={handleRandom}
          onAnalyze={handleAnalyze}
        />
      ),
    },
    {
      key: 'settings',
      label: (
        <span>
          <SettingOutlined /> 设置
        </span>
      ),
      children: (
        <SettingsPage model={model} busy={busy} onSaveConfig={handleSaveConfig} />
      ),
    },
  ]

  return (
    <div className="yj-shell">
      <header className="yj-top">
        <Flex justify="space-between" align="center">
          <Space size={10}>
            <Avatar size={42} className="yj-avatar" icon={<FireOutlined />} />
            <div>
              <Title level={4} className="yj-title">
                舆见
              </Title>
              <Text type="secondary">B站舆情雷达 · Ant Design</Text>
            </div>
          </Space>
          <Tag color="magenta">H5 / 小程序</Tag>
        </Flex>
      </header>

      {loadError && (
        <Alert
          type="error"
          showIcon
          message="后端 API 未连接"
          description={`${loadError}。请确认 python app.py 已启动。`}
          className="yj-load-error"
          action={
            <Button size="small" icon={<ReloadOutlined />} onClick={() => window.location.reload()}>
              重试
            </Button>
          }
        />
      )}

      {loading ? (
        <Card className="yj-card">
          <Skeleton active paragraph={{ rows: 8 }} />
        </Card>
      ) : (
        <Tabs
          className="yj-tabs"
          tabPosition="bottom"
          activeKey={tab}
          onChange={setTab}
          items={items}
          animated={false}
        />
      )}
    </div>
  )
}
