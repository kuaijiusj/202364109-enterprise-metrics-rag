import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const readJson = (rel) => JSON.parse(readFileSync(path.join(root, rel), 'utf8'));
const v1 = readJson('01_数据/knowledge_v1.json');
const v2 = readJson('01_数据/knowledge_v2.json');
const manual = readJson('02_分析/手工指标卡基准.json');
const compare = readJson('02_分析/字段级比对.json');
const conflicts = readJson('02_分析/conflicts.json');
const evaluation = readJson('02_分析/评测逐题结果.json');

const styles = {
  title: { bold: true, size: 18, fill: '#2F5597', color: '#FFFFFF', align: 'center', valign: 'center' },
  th: { bold: true, fill: '#4472C4', color: '#FFFFFF', align: 'center', valign: 'center', wrap: true, border: 'thin' },
  td: { valign: 'top', wrap: true, border: 'thin' },
  alt: { valign: 'top', wrap: true, border: 'thin', fill: '#F0F4FA' },
  kpiLabel: { bold: true, fill: '#D9E2F3', color: '#2F5597', align: 'center', valign: 'center', border: 'thin' },
  kpiValue: { bold: true, size: 18, fill: '#FFFFFF', color: '#2F5597', align: 'center', valign: 'center', border: 'thin' },
  pct: { format: '0.00%', align: 'right', valign: 'top', border: 'thin' },
  num: { format: '0', align: 'right', valign: 'top', border: 'thin' },
  date: { format: 'yyyy-mm-dd', align: 'center', valign: 'top', border: 'thin' },
  pass: { fill: '#C6EFCE', color: '#006100', bold: true, align: 'center', border: 'thin' },
  fail: { fill: '#FFC7CE', color: '#9C0006', bold: true, align: 'center', border: 'thin' },
};

const cardHeaders = ['指标ID','指标名称','别名','主题域','业务定义','计算公式','统计口径','数据源','责任部门','版本','生效日期','适用至','状态','关联报表','来源文档','原文位置','备注'];
const cardRows = (cards) => cards.map(c => [
  c.card_id, c.name, (c.aliases||[]).join('；'), c.theme, c.business_definition, c.formula, c.statistical_scope,
  c.data_source, c.owner_department, c.version, c.effective_date ? {d:c.effective_date} : '', c.valid_to ? {d:c.valid_to} : '',
  c.status, c.related_reports, c.source_document, c.source_location, c.notes || ''
]);
const commonCard = {
  freeze: {rows:1, cols:1}, filter: `A1:Q${cardRows(v2).length+1}`,
  columns: {'A':12,'B':24,'C':24,'D':14,'E':42,'F':44,'G':48,'H':30,'I':24,'J':18,'K':13,'L':13,'M':12,'N':34,'O':30,'P':42,'Q':48},
  rowHeights: Object.fromEntries(Array.from({length:65},(_,i)=>[String(i+1), i===0?32:78])),
};

const evalRows = evaluation.map(r => [
  r.id, r.question, r.expected_type, r.actual_type, r.expected_ids.join('、'), r.actual_ids.join('、'),
  r.keyword_ok ? '是' : '否', r.citation_ok ? '是' : '否', r.passed ? '通过' : '失败', r.elapsed_ms, r.answer
]);
const conflictRows = conflicts.map(c => [c.id,c.type,c.indicators.join('、'),c.issue,c.ruling,c.basis,c.failure]);
const compareRows = compare.map(r => [r.card_id,r.fields_total,r.fields_matched,r.field_accuracy,r.mismatches.join('；')||'无',r.review_note]);
const manualRows = manual.map(c => [c.card_id,c.name,(c.aliases||[]).join('；'),c.theme,c.business_definition,c.formula,c.statistical_scope,c.data_source,c.owner_department,c.version,c.effective_date?{d:c.effective_date}:'',c.related_reports,c.source_location,c.manual_basis]);

const changeRows = [
  ['FIN-004','指标卡','v3.1旧公式','v3.1-CR-B-01新公式','2026-12-01','集团合并报表；管理报表；披露底稿','毛利率问答；暗题第5、10题','需营业收入、营业成本、运费明细'],
  ['OPS-013','指标卡','2026Q3原文列示','已作废，适用至2026-06-30','2026-07-01','运营周报；月报；门店看板','履约时效问答；暗题第4题','改用OPS-009与OPS-010'],
  ['FIN-003','上游依赖','毛利=营业收入-营业成本','逻辑不变，但FIN-004成本口径变化','2026-12-01','管理报表','毛利率变化解释','注意运费单列影响'],
  ['FIN-002','上游依赖','营业成本=主营+其他','毛利率使用时剔除运费','2026-12-01','管理报表；成本分析','毛利率变化解释','需成本明细'],
  ['OPS-009','替代指标','履约率','继续作为现行替代指标','2026-07-01','履约考核','履约时效替代问答','无'],
  ['OPS-010','替代指标','库存周转天数','继续作为现行替代指标','2026-07-01','库存运营','履约时效替代问答','无'],
  ['knowledge_v1.json','知识库','v1快照','保留，可追溯','—','—','版本对比','不得覆盖'],
  ['knowledge_v2.json','知识库','—','现行v2','2026-12-15','—','应用与评测','由脚本可重建'],
];

const clarificationRows = [
  ['Q01','客单价','运营OPS-005、销售SAL-008、会员日常口径','请确认报表场景与分母','待确认','正式制度已明确两种口径；邮件三建议不作为依据'],
  ['Q02','复购率','客户OPS-014、会员SAL-011','请确认部门口径与统计周期','待确认','自然年/滚动周期需业务方补充'],
  ['Q03','会员渗透率','成交客户OPS-018、总客户SAL-018','请确认分母范围','待确认','跨部门比较需统一分母'],
  ['Q04','退款率','订单OPS-006、金额OPS-007','请确认订单口径或金额口径','待确认','运营报表默认订单口径'],
  ['Q05','毛利率','财务FIN-004、运营OPS-021','请确认含税口径与使用场景','待确认','2026-12-01起财务公式变更'],
];

const overviewRows = [
  ['指标口径治理成果总览（孙佳 202364109）', null, null, null, null, null, null, null, null],
  [null,null,null,null,null,null,null,null,null],
  ['指标卡总数','手工基准卡','冲突清单','评测准确率','引用命中率','字段完整率','平均响应(ms)','超范围拒答','澄清率'],
  [{f:'=COUNTA(指标卡v2!A2:A65)'},{f:'=COUNTA(手工基准卡!A2:A11)'},{f:'=COUNTA(冲突清单!A2:A13)'},{f:'=IF(COUNTA(评测集!A2:A31)=0,"",COUNTIF(评测集!I2:I31,"通过")/COUNTA(评测集!A2:A31))'},{f:'=IF(COUNTA(评测集!A2:A31)=0,"",COUNTIF(评测集!H2:H31,"是")/COUNTA(评测集!A2:A31))'},{f:'=IF(COUNTA(指标卡v2!A2:A65)=0,"",(COUNTA(指标卡v2!B2:B65)+COUNTA(指标卡v2!C2:C65)+COUNTA(指标卡v2!D2:D65)+COUNTA(指标卡v2!E2:E65)+COUNTA(指标卡v2!F2:F65)+COUNTA(指标卡v2!G2:G65)+COUNTA(指标卡v2!H2:H65)+COUNTA(指标卡v2!I2:I65)+COUNTA(指标卡v2!J2:J65)+COUNTA(指标卡v2!K2:K65)+COUNTA(指标卡v2!N2:N65)+COUNTA(指标卡v2!P2:P65))/(COUNTA(指标卡v2!A2:A65)*12))'},{f:'=AVERAGE(评测集!J2:J31)'},{f:'=COUNTIF(评测集!C2:C31,"refuse")/COUNTA(评测集!A2:A31)'},{f:'=COUNTIF(评测集!D2:D31,"clarify")/COUNTA(评测集!A2:A31)'}],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  [null,null,null,null,null,null,null,null,null],
  ['题型','题数','通过数','通过率','字段','完整率'],
  ...Array.from({length:12},(_,i)=>{
    const row=[null,null,null,null,null,null];
    if(i<5){
      const t=['answer','clarify','conflict','no_data','refuse'][i]; const r=24+i;
      row[0]=t; row[1]={f:`=COUNTIF(评测集!C2:C31,A${r})`}; row[2]={f:`=COUNTIFS(评测集!C2:C31,A${r},评测集!I2:I31,"通过")`}; row[3]={f:`=IF(OR(B${r}="",B${r}=0),"",C${r}/B${r})`};
    }
    const name=['指标名称','别名','主题域','业务定义','计算公式','统计口径','数据源','责任部门','版本','生效日期','关联报表','原文位置'][i];
    const col=['B','C','D','E','F','G','H','I','J','K','N','P'][i];
    row[4]=name; row[5]={f:`=IF(COUNTA(指标卡v2!A2:A65)=0,"",COUNTA(指标卡v2!${col}2:${col}65)/COUNTA(指标卡v2!A2:A65))`};
    return row;
  }),
];

const sheets = [
  {
    name:'总览', rows:overviewRows, merges:['A1:I1'],
    styles, styleRanges:[
      {range:'A1:I1',style:'title'},{range:'A3:I3',style:'kpiLabel'},{range:'A4:I4',style:'kpiValue'},
      {range:'A23:F23',style:'th'},
      {range:'D24:D28',style:'pct'},{range:'F24:F35',style:'pct'},
    ],
    columns:{A:18,B:18,C:18,D:18,E:18,F:18,G:18,H:18,I:18}, rowHeights:{'1':36,'3':28,'4':36,'23':28},
    charts:[
      {type:'clusteredColumn',data:'A23:C28',at:'A6',title:'按题型的通过数量',width:520,height:300},
      {type:'clusteredBar',data:'E23:F35',at:'F6',title:'指标卡字段完整率',width:560,height:300},
    ],
  },
  {name:'指标卡v1',rows:[cardHeaders,...cardRows(v1)],styles,styleRanges:[{range:'A1:Q1',style:'th'},{range:'K2:L65',style:'date'}],...commonCard},
  {name:'指标卡v2',rows:[cardHeaders,...cardRows(v2)],styles,styleRanges:[{range:'A1:Q1',style:'th'},{range:'K2:L65',style:'date'}],...commonCard},
  {name:'手工基准卡',rows:[['指标ID','指标名称','别名','主题域','业务定义','计算公式','统计口径','数据源','责任部门','版本','生效日期','关联报表','原文位置','人工核验说明'],...manualRows],styles,styleRanges:[{range:'A1:N1',style:'th'},{range:'K2:K11',style:'date'}],freeze:{rows:1,cols:1},filter:'A1:N11',columns:{A:12,B:24,C:24,D:14,E:42,F:44,G:48,H:30,I:24,J:18,K:13,L:34,M:42,N:48},rowHeights:Object.fromEntries(Array.from({length:11},(_,i)=>[String(i+1),i===0?32:82]))},
  {name:'字段比对',rows:[['指标ID','字段总数','匹配字段数','字段准确率','不一致字段','核验说明'],...compareRows],styles,styleRanges:[{range:'A1:F1',style:'th'},{range:'D2:D11',style:'pct'}],freeze:{rows:1,cols:1},filter:'A1:F11',columns:{A:14,B:14,C:14,D:16,E:28,F:60},rowHeights:{'1':32}},
  {name:'冲突清单',rows:[['冲突ID','冲突类型','涉及指标','问题描述','裁定结论','依据','失效条件'],...conflictRows],styles,styleRanges:[{range:'A1:G1',style:'th'}],freeze:{rows:1,cols:1},filter:'A1:G13',columns:{A:12,B:22,C:28,D:52,E:56,F:52,G:44},rowHeights:Object.fromEntries(Array.from({length:13},(_,i)=>[String(i+1),i===0?32:88]))},
  {name:'评测集',rows:[['题号','问题','期望类型','实际类型','期望卡号','实际卡号','关键词命中','引用命中','结果','响应(ms)','回答原文'],...evalRows],styles,styleRanges:[{range:'A1:K1',style:'th'}],freeze:{rows:1,cols:1},filter:'A1:K31',columns:{A:10,B:46,C:16,D:16,E:26,F:26,G:14,H:14,I:12,J:14,K:90},rowHeights:Object.fromEntries(Array.from({length:31},(_,i)=>[String(i+1),i===0?32:72])),conditionalFormats:[{range:'I2:I31',op:'==',value:'"通过"',style:{fill:'#C6EFCE',color:'#006100',bold:true}},{range:'I2:I31',op:'==',value:'"失败"',style:{fill:'#FFC7CE',color:'#9C0006',bold:true}}]},
  {name:'变更影响',rows:[['对象','类型','v1','v2','生效日期','关联报表','历史问答','补充数据/说明'],...changeRows],styles,styleRanges:[{range:'A1:H1',style:'th'}],freeze:{rows:1,cols:1},filter:'A1:H9',columns:{A:22,B:16,C:34,D:40,E:14,F:38,G:38,H:40},rowHeights:Object.fromEntries(Array.from({length:9},(_,i)=>[String(i+1),i===0?32:68]))},
  {name:'澄清单',rows:[['编号','主题','歧义点','追问问题','状态','说明'],...clarificationRows],styles,styleRanges:[{range:'A1:F1',style:'th'}],freeze:{rows:1,cols:1},filter:'A1:F6',columns:{A:10,B:18,C:44,D:40,E:14,F:52},rowHeights:Object.fromEntries(Array.from({length:6},(_,i)=>[String(i+1),i===0?32:62]))},
];

export default { sheets };
