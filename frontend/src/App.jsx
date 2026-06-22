import React, { useState, useEffect } from 'react'
import './index.css'

const API_BASE = 'http://localhost:5000'

function App(){
  const [projects, setProjects] = useState([])
  const [form, setForm] = useState({name:'',date:'',place:'',participants:''})
  const [selected, setSelected] = useState(null)
  const [expense, setExpense] = useState({purpose:'吃',amount:'',payer:'',note:''})
  const [message, setMessage] = useState(null) // {type:'error'|'success', text}
  const [loading, setLoading] = useState(false)

  useEffect(()=>{ loadProjects() },[])
  function loadProjects(){
    fetch(`${API_BASE}/api/projects`).then(r=>r.json()).then(setProjects).catch(console.error)
  }
  function createProject(){
    const participants = form.participants.split(',').map(s=>s.trim()).filter(Boolean)
    if(!form.name){ setMessage({type:'error', text:'请填写项目名称'}); return }
    if(participants.length === 0){ setMessage({type:'error', text:'请至少填写一个参与人'}); return }
    const payload = {name: form.name, date: form.date, place: form.place, participants}
    setLoading(true)
    fetch(`${API_BASE}/api/projects`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
      .then(res=>{
        if(!res.ok) throw new Error('创建失败')
        return res.json()
      })
      .then(()=>{ setForm({name:'',date:'',place:'',participants:''}); loadProjects(); setMessage({type:'success', text:'项目创建成功'}) })
      .catch(e=> setMessage({type:'error', text: e.message || '创建失败'}))
      .finally(()=> setLoading(false))
  }
  function selectProject(p){
    fetch(`${API_BASE}/api/projects/${p.id}`).then(r=>r.json()).then(data=> setSelected(data))
  }
  function addExpense(){
    if(!selected) return
    const amt = parseFloat(expense.amount)
    if(Number.isNaN(amt) || amt <= 0){ setMessage({type:'error', text:'请输入正确的金额（>0）'}); return }
    if(!expense.payer || selected.participants.indexOf(expense.payer) === -1){ setMessage({type:'error', text:'付款人必须是参与人之一'}); return }
    setLoading(true)
    fetch(`${API_BASE}/api/projects/${selected.id}/expenses`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...expense, amount: amt})})
      .then(res=>{
        if(!res.ok) throw new Error('添加支出失败')
        return res.json()
      })
      .then(()=>{ setExpense({purpose:'吃',amount:'',payer:'',note:''}); selectProject(selected); loadProjects(); setMessage({type:'success', text:'支出添加成功'}) })
      .catch(e=> setMessage({type:'error', text: e.message || '添加失败'}))
      .finally(()=> setLoading(false))
  }

  const total = selected ? (selected.expenses || []).reduce((s,e)=>s+parseFloat(e.amount || 0), 0) : 0
  const perShare = selected && selected.participants && selected.participants.length>0 ? (total/selected.participants.length) : 0

  return (<div className="container">
    {message && (<div className={`msg ${message.type}`}>{message.text}</div>)}
    <h2>项目列表</h2>
    <div>
      {projects.map(p=> (<div key={p.id} className="card"><b>{p.name}</b> ({p.date}) - {p.place} <br/> 同行: {p.participants.join(',')} <br/> <button onClick={()=>selectProject(p)}>查看</button></div>))}
    </div>

    <h3>创建项目</h3>
    <input placeholder="名称" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} /> <br/>
    <input placeholder="日期" value={form.date} onChange={e=>setForm({...form,date:e.target.value})} /> <br/>
    <input placeholder="地点" value={form.place} onChange={e=>setForm({...form,place:e.target.value})} /> <br/>
    <input placeholder="参与人，用逗号分隔" value={form.participants} onChange={e=>setForm({...form,participants:e.target.value})} /> <br/>
    <button onClick={createProject} disabled={loading}>创建</button>

    {selected && (<div>
      <h3>项目详情: {selected.name}</h3>
      <div>参与人: {selected.participants.join(', ')}</div>
      <div>总支出: {total.toFixed(2)} 元，均摊: {perShare.toFixed(2)} 元/人</div>
      <h4>支出</h4>
      {selected.expenses.map(e=> (<div key={e.id}>{e.purpose} - {e.amount} - {e.payer} - {e.note}</div>))}

      <h4>添加支出</h4>
      <select value={expense.purpose} onChange={e=>setExpense({...expense,purpose:e.target.value})}>
        <option>单程车票/机票</option>
        <option>住宿</option>
        <option>吃</option>
        <option>纪念品</option>
        <option>市内交通</option>
        <option>其他</option>
      </select><br/>
      <input placeholder="金额" value={expense.amount} onChange={e=>setExpense({...expense,amount:e.target.value})} /><br/>
      <input placeholder="付款人" value={expense.payer} onChange={e=>setExpense({...expense,payer:e.target.value})} /><br/>
      <input placeholder="备注" value={expense.note} onChange={e=>setExpense({...expense,note:e.target.value})} /><br/>
      <button onClick={addExpense} disabled={loading}>添加支出</button>

      <h4>每人净额(正=应收, 负=应付)</h4>
      <pre>{JSON.stringify(selected.balance, null, 2)}</pre>
      <h4>结算建议</h4>
      {selected.settlements.map((s,i)=>(<div key={i}>{s.from} -> {s.to}: {s.amount} 元</div>))}

    </div>)}

  </div>)
}

export default App
