import { useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'https://talentlens-ai-docker.onrender.com'

const navigation = [
  { id: 'dashboard', icon: '▦', label: 'Dashboard', group: 'WORKSPACE' },
  { id: 'screening', icon: '◉', label: 'Resume screening', group: 'WORKSPACE' },
  { id: 'jobs', icon: '▤', label: 'Job analyzer', group: 'WORKSPACE' },
  { id: 'matching', icon: '⇄', label: 'Match analysis', group: 'WORKSPACE' },
  { id: 'candidates', icon: '♙', label: 'Candidates', group: 'MANAGE' },
  { id: 'knowledge', icon: '◇', label: 'Knowledge base', group: 'MANAGE' },
  { id: 'settings', icon: '⚙', label: 'Settings', group: 'MANAGE' },
]

function App() {
  const [activePage, setActivePage] = useState('dashboard')
  const [candidate, setCandidate] = useState(null)
  const [jobAnalysis, setJobAnalysis] = useState(null)
  const [matchResult, setMatchResult] = useState(null)
  const [jobDescription, setJobDescription] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [fileName, setFileName] = useState('')
  const [screeningMode, setScreeningMode] = useState('single')
  const [bulkResults, setBulkResults] = useState(null)
  const [bulkMatchResults, setBulkMatchResults] = useState(null)
  const [shortlistedFiles, setShortlistedFiles] = useState([])
  const [expandedBulkCandidate, setExpandedBulkCandidate] = useState(null)

  const currentPage = navigation.find((item) => item.id === activePage)
  const pageTitle = currentPage?.label || 'Dashboard'

  async function uploadResume(event) {
    const file = event.target.files?.[0]
    if (!file) return

    setError('')
    setNotice('')
    setLoading(true)
    setFileName(file.name)

    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch(`${API_BASE}/upload-resume`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Resume upload failed.')
      }

      setCandidate(data.candidate_profile)
      setMatchResult(null)
      setNotice('Resume uploaded and processed successfully.')
    } catch (err) {
      setError(`${err.message} Make sure the backend is running.`)
    } finally {
      setLoading(false)
      event.target.value = ''
    }
  }

  async function uploadMultiple(event) {
    const files = Array.from(event.target.files || [])
    if (!files.length) return

    if (files.length > 20) {
      setError('You can upload a maximum of 20 resumes in one batch.')
      event.target.value = ''
      return
    }

    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))

    setLoading(true)
    setError('')
    setNotice('')
    setBulkResults(null)
    setBulkMatchResults(null)
    setShortlistedFiles([])
    setExpandedBulkCandidate(null)

    try {
      const response = await fetch(`${API_BASE}/upload-resumes`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Bulk resume upload failed.')
      }

      setBulkResults(data)
      setNotice(
        `Bulk processing completed: ${data.successful} successful, ${data.failed} failed.`
      )
    } catch (err) {
      setError(err.message || 'Unable to process the selected resumes.')
    } finally {
      setLoading(false)
      event.target.value = ''
    }
  }

  async function analyzeJob(event) {
    event.preventDefault()
    setError('')
    setNotice('')
    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/analyze-job-description`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_description: jobDescription }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Job analysis failed.')
      }

      setJobAnalysis(data.job_analysis)
      setMatchResult(null)
      setBulkMatchResults(null)
      setNotice('Job description analyzed successfully.')
    } catch (err) {
      setError(`${err.message} Make sure the backend is running.`)
    } finally {
      setLoading(false)
    }
  }

  async function runMatching() {
    if (!candidate || !jobAnalysis) return

    setError('')
    setNotice('')
    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/match-resume-to-job`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_profile: candidate,
          job_analysis: jobAnalysis,
        }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Matching failed.')
      }

      setMatchResult(data.match_result)
      setActivePage('matching')
      setNotice('Match analysis completed.')
    } catch (err) {
      setError(`${err.message} Make sure the backend is running.`)
    } finally {
      setLoading(false)
    }
  }

  async function runBulkMatching() {
    if (!jobAnalysis || !bulkResults?.results) return

    const candidates = bulkResults.results
      .filter((item) => item.status === 'success' && item.candidate_profile)
      .map((item) => ({
        filename: item.filename,
        candidate_profile: item.candidate_profile,
      }))

    if (!candidates.length) {
      setError('No successfully processed resumes are available to match.')
      return
    }

    setError('')
    setNotice('')
    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/match-resumes-to-job`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidates,
          job_analysis: jobAnalysis,
        }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Bulk matching failed.')
      }

      setBulkMatchResults(data)
      setExpandedBulkCandidate(null)
      setShortlistedFiles([])
      setActivePage('matching')
      setNotice(
        `Batch matching completed: ${data.successful} successful, ${data.failed} failed.`
      )
    } catch (err) {
      setError(`${err.message} Make sure the backend is running.`)
    } finally {
      setLoading(false)
    }
  }

  function toggleShortlist(filename) {
    setShortlistedFiles((current) =>
      current.includes(filename)
        ? current.filter((item) => item !== filename)
        : [...current, filename]
    )
  }

  function toggleBulkCandidateDetails(filename) {
    setExpandedBulkCandidate((current) =>
      current === filename ? null : filename
    )
  }

  function navigate(page) {
    setActivePage(page)
    setError('')
    setNotice('')
  }

  function renderDashboard() {
    return (
      <>
        <section className="welcome-panel">
          <div>
            <span className="eyebrow">RECRUITMENT INTELLIGENCE</span>
            <h2>Make better hiring decisions.</h2>
            <p>Understand candidate experience, evaluate job requirements, and explore explainable skill matches.</p>
            <button className="primary-button" onClick={() => navigate('screening')}>
              Start screening <span>→</span>
            </button>
          </div>
          <div className="welcome-art" aria-hidden="true">
            <div className="art-orbit orbit-one" />
            <div className="art-orbit orbit-two" />
            <div className="art-center">TL</div>
            <span className="art-node node-one">✦</span>
            <span className="art-node node-two">⌘</span>
            <span className="art-node node-three">✓</span>
          </div>
        </section>

        <div className="section-heading">
          <div>
            <h3>Workspace overview</h3>
            <p>Your recruitment activity at a glance</p>
          </div>
          <span className="live-label"><span /> API workspace</span>
        </div>

        <div className="stat-grid">
          <div className="stat-card">
            <div className="stat-icon purple">♙</div>
            <span className="stat-label">Resumes processed</span>
            <strong>{candidate ? '1' : '0'}</strong>
            <small>{candidate ? 'One resume in this session' : 'No screening activity yet'}</small>
          </div>
          <div className="stat-card">
            <div className="stat-icon blue">▤</div>
            <span className="stat-label">Jobs analyzed</span>
            <strong>{jobAnalysis ? '1' : '0'}</strong>
            <small>{jobAnalysis ? 'One job in this session' : 'No job descriptions yet'}</small>
          </div>
          <div className="stat-card">
            <div className="stat-icon green">⇄</div>
            <span className="stat-label">Matches completed</span>
            <strong>{matchResult ? '1' : '0'}</strong>
            <small>{matchResult ? 'One match in this session' : 'No match analysis yet'}</small>
          </div>
          <div className="stat-card">
            <div className="stat-icon orange">◇</div>
            <span className="stat-label">Knowledge base</span>
            <strong>—</strong>
            <small>Not connected yet</small>
          </div>
        </div>

        <div className="content-grid">
          <section className="panel">
            <div className="panel-heading">
              <div><h3>Quick actions</h3><p>Continue with your recruitment workflow</p></div>
            </div>
            <button className="action-row" onClick={() => navigate('screening')}>
              <span className="action-icon purple">↑</span>
              <span><strong>Upload a resume</strong><small>Extract candidate information from PDF or DOCX</small></span>
              <b>→</b>
            </button>
            <button className="action-row" onClick={() => navigate('jobs')}>
              <span className="action-icon blue">▤</span>
              <span><strong>Analyze a job description</strong><small>Identify skills, responsibilities and qualifications</small></span>
              <b>→</b>
            </button>
            <button className="action-row" onClick={() => navigate('matching')}>
              <span className="action-icon green">⇄</span>
              <span><strong>Run a match analysis</strong><small>Compare an extracted profile with job requirements</small></span>
              <b>→</b>
            </button>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div><h3>Current session</h3><p>Work completed in this browser session</p></div>
            </div>
            <div className="session-item">
              <span className={`status-dot ${candidate ? 'done' : ''}`} />
              <div><strong>Resume profile</strong><small>{candidate?.name || 'Waiting for resume upload'}</small></div>
              <span className="session-status">{candidate ? 'Ready' : 'Pending'}</span>
            </div>
            <div className="session-item">
              <span className={`status-dot ${jobAnalysis ? 'done' : ''}`} />
              <div><strong>Job analysis</strong><small>{jobAnalysis?.job_title || 'Waiting for job description'}</small></div>
              <span className="session-status">{jobAnalysis ? 'Ready' : 'Pending'}</span>
            </div>
            <div className="session-item">
              <span className={`status-dot ${matchResult ? 'done' : ''}`} />
              <div><strong>Match result</strong><small>{matchResult ? `${matchResult.overall_score}% overall match` : 'Not generated yet'}</small></div>
              <span className="session-status">{matchResult ? 'Ready' : 'Pending'}</span>
            </div>
            <p className="muted-note">Session data is held in browser memory and is not yet saved to a database.</p>
          </section>
        </div>
      </>
    )
  }

  function renderScreening() {
    return (
      <div className="page-column">
        <section className="page-intro">
          <span className="eyebrow">CANDIDATE INTAKE</span>
          <h2>Resume screening</h2>
          <p>Upload a candidate resume to extract structured information for further analysis.</p>
        </section>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button
            type="button"
            className={screeningMode === 'single' ? 'primary-button' : 'secondary-button'}
            aria-pressed={screeningMode === 'single'}
            onClick={() => setScreeningMode('single')}
          >
            Single Resume
          </button>
          <button
            type="button"
            className={screeningMode === 'multiple' ? 'primary-button' : 'secondary-button'}
            aria-pressed={screeningMode === 'multiple'}
            onClick={() => setScreeningMode('multiple')}
          >
            Multiple Resumes
          </button>
        </div>

        {screeningMode === 'single' ? (
          <section className="panel upload-panel">
            <div className="upload-symbol">↑</div>
            <h3>Upload candidate resume</h3>
            <p>Choose a PDF or DOCX file. Maximum file size: 5 MB.</p>
            <label className="primary-button upload-button">
              {loading ? 'Processing...' : 'Choose resume'}
              <input type="file" accept=".pdf,.docx" onChange={uploadResume} disabled={loading} />
            </label>
            <small className="file-hint">{fileName || 'PDF or DOCX · Maximum 5 MB'}</small>
          </section>
        ) : (
          <>
            <section className="panel upload-panel">
              <div className="upload-symbol">↑</div>
              <h3>Upload multiple candidate resumes</h3>
              <p>Select multiple PDF or DOCX files together. Maximum 5 MB per file and 20 files per batch.</p>
              <label className="primary-button upload-button">
                {loading ? 'Processing batch...' : 'Choose multiple resumes'}
                <input
                  type="file"
                  accept=".pdf,.docx"
                  multiple
                  onChange={uploadMultiple}
                  disabled={loading}
                />
              </label>
              <small className="file-hint">
                Each file is processed independently; unsuccessful files won't prevent others from processing.
              </small>
            </section>

            {bulkResults && (
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Batch processing results</h3>
                    <p>{bulkResults.total} files submitted</p>
                  </div>
                  <span className="tag success">{bulkResults.successful} successful</span>
                </div>
                <p>
                  Failed: <strong>{bulkResults.failed}</strong>
                </p>
                {bulkResults.results.map((item, index) => (
                  <div className="session-item" key={`${item.filename}-${index}`}>
                    <span className={`status-dot ${item.status === 'success' ? 'done' : ''}`} />
                    <div>
                      <strong>{item.filename}</strong>
                      {item.status === 'success' ? (
                        <>
                          <small>
                            Candidate: {item.candidate_profile?.name || 'Name not extracted'}
                          </small>
                          <small>
                            Skills extracted: {item.candidate_profile?.skills?.length || 0}
                          </small>
                          {item.candidate_profile?.skills?.length > 0 && (
                            <div className="tag-list" style={{ marginTop: 8 }}>
                              {item.candidate_profile.skills.slice(0, 12).map((skill, skillIndex) => (
                                <span className="tag" key={`${skill}-${skillIndex}`}>{skill}</span>
                              ))}
                            </div>
                          )}
                        </>
                      ) : (
                        <small className="tag warning">
                          Failed: {item.error || 'Could not process this file'}
                        </small>
                      )}
                    </div>
                    <span className={`tag ${item.status === 'success' ? 'success' : 'warning'}`}>
                      {item.status}
                    </span>
                  </div>
                ))}
              </section>
            )}
          </>
        )}
        {candidate && (
          <section className="panel">
            <div className="panel-heading"><div><h3>Extracted candidate profile</h3><p>Information returned by the resume parser</p></div><span className="tag success">Processed</span></div>
            <div className="profile-header">
              <div className="avatar">{(candidate.name || 'C').charAt(0).toUpperCase()}</div>
              <div><h3>{candidate.name || 'Candidate name unavailable'}</h3><p>{candidate.email || 'No email detected'} {candidate.location ? ` · ${candidate.location}` : ''}</p></div>
            </div>
            <div className="profile-columns">
              <div><h4>Professional summary</h4><p>{candidate.professional_summary || 'No summary detected.'}</p></div>
              <div><h4>Contact</h4><p>{candidate.phone || 'No phone detected'}</p></div>
            </div>
            <h4>Extracted skills ({candidate.skills?.length || 0})</h4>
            <div className="tag-list">{(candidate.skills || []).map((skill, index) => <span className="tag" key={`${skill}-${index}`}>{skill}</span>)}</div>
            <div className="profile-columns">
              <div><h4>Education</h4>{(candidate.education || []).map((item, index) => <p className="detail-line" key={index}><strong>{item.degree || 'Education'}</strong><br />{item.institution || 'Institution not detected'} {item.year ? `· ${item.year}` : ''}</p>)}</div>
              <div><h4>Experience</h4>{(candidate.experience || []).map((item, index) => <p className="detail-line" key={index}><strong>{item.job_title || 'Role not detected'}</strong><br />{item.company || 'Company not detected'} {item.duration ? `· ${item.duration}` : ''}</p>)}</div>
            </div>
            <button className="primary-button" onClick={() => navigate('jobs')}>Continue to job analysis →</button>
          </section>
        )}
      </div>
    )
  }

  function renderJobs() {
    return (
      <div className="page-column">
        <section className="page-intro">
          <span className="eyebrow">JOB INTELLIGENCE</span>
          <h2>Job description analyzer</h2>
          <p>Understand the role before comparing candidates. Paste a complete job description below.</p>
        </section>
        <form className="panel form-panel" onSubmit={analyzeJob}>
          <label htmlFor="job-description">Job description</label>
          <textarea id="job-description" value={jobDescription} onChange={(event) => setJobDescription(event.target.value)} placeholder="Paste the job title, responsibilities, required skills, preferred qualifications and experience..." minLength={30} maxLength={20000} required />
          <div className="form-footer"><small>{jobDescription.length} / 20,000 characters · Minimum 30</small><button className="primary-button" type="submit" disabled={loading || jobDescription.trim().length < 30}>{loading ? 'Analyzing...' : 'Analyze job description →'}</button></div>
        </form>
        {jobAnalysis && (
          <section className="panel">
            <div className="panel-heading"><div><h3>Job analysis results</h3><p>Structured output from the job analyzer</p></div><span className="tag success">Analyzed</span></div>
            <div className="job-title-block"><span className="eyebrow">DETECTED ROLE</span><h2>{jobAnalysis.job_title || 'Job title not detected'}</h2><p>{jobAnalysis.company || 'Company not detected'}</p></div>
            <div className="profile-columns">
              <div><h4>Required skills ({jobAnalysis.required_skills?.length || 0})</h4><div className="tag-list">{(jobAnalysis.required_skills || []).map((skill, index) => <span className="tag required" key={index}>{skill}</span>)}</div></div>
              <div><h4>Preferred skills ({jobAnalysis.preferred_skills?.length || 0})</h4><div className="tag-list">{(jobAnalysis.preferred_skills || []).map((skill, index) => <span className="tag" key={index}>{skill}</span>)}</div></div>
            </div>
            <div className="profile-columns">
              <div><h4>Experience</h4><p>{jobAnalysis.minimum_experience || 'Not specified'}</p></div>
              <div><h4>Education requirements</h4><p>{(jobAnalysis.education_requirements || []).join(', ') || 'Not specified'}</p></div>
            </div>
            <h4>Responsibilities</h4>
            <ul className="result-list">{(jobAnalysis.responsibilities || []).map((item, index) => <li key={index}>{item}</li>)}</ul>
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 16 }}>
              {candidate && (
                <button
                  className="primary-button"
                  disabled={loading}
                  onClick={runMatching}
                >
                  {loading ? 'Matching...' : 'Compare with uploaded resume →'}
                </button>
              )}

              {bulkResults?.results?.some((item) => item.status === 'success' && item.candidate_profile) && (
                <button
                  className="primary-button"
                  disabled={loading}
                  onClick={runBulkMatching}
                >
                  {loading
                    ? 'Matching batch...'
                    : `Match ${bulkResults.results.filter((item) => item.status === 'success' && item.candidate_profile).length} resumes against this job →`}
                </button>
              )}
            </div>

            {!candidate && !bulkResults?.results?.some((item) => item.status === 'success' && item.candidate_profile) && (
              <p className="muted-note">
                Upload one resume or a batch of resumes before running match analysis.
              </p>
            )}
          </section>
        )}
      </div>
    )
  }

  function renderMatching() {
    return (
      <div className="page-column">
        <section className="page-intro">
          <span className="eyebrow">EXPLAINABLE EVALUATION</span>
          <h2>Match analysis</h2>
          <p>Compare the candidate profile against analyzed job requirements.</p>
        </section>
        {!matchResult && !bulkMatchResults ? (
          <section className="panel empty-state">
            <div className="empty-icon">⇄</div>
            <h3>No match analysis yet</h3>
            <p>To generate a match, upload a resume and analyze a job description first.</p>
            <div className="empty-actions"><button className="secondary-button" onClick={() => navigate('screening')}>Upload resume</button><button className="primary-button" onClick={() => navigate('jobs')}>Analyze a job</button></div>
          </section>
        ) : (
          <>
            {matchResult && (
              <section className="panel">
                <div className="panel-heading"><div><h3>Candidate-job comparison</h3><p>{matchResult.candidate_name || 'Candidate'} · {matchResult.job_title || 'Job role'}</p></div><span className="tag success">{matchResult.match_level}</span></div>
            <div className="score-area">
              <div className="score-circle"><strong>{matchResult.overall_score}%</strong><span>Match score</span></div>
              <div><span className="eyebrow">OVERALL ASSESSMENT</span><h2>{matchResult.match_level}</h2><p>{matchResult.explanation}</p></div>
            </div>
            <h4>Skill comparison</h4>
            <div className="profile-columns">
              <div><h4>Matched required skills</h4><div className="tag-list">{(matchResult.skill_details?.matched_required || []).map((item, i) => <span className="tag success" key={i}>{item}</span>)}</div></div>
              <div><h4>Missing required skills</h4><div className="tag-list">{(matchResult.skill_details?.missing_required || []).map((item, i) => <span className="tag warning" key={i}>{item}</span>)}</div></div>
              <div><h4>Matched preferred skills</h4><div className="tag-list">{(matchResult.skill_details?.matched_preferred || []).map((item, i) => <span className="tag success" key={i}>{item}</span>)}</div></div>
              <div><h4>Missing preferred skills</h4><div className="tag-list">{(matchResult.skill_details?.missing_preferred || []).map((item, i) => <span className="tag" key={i}>{item}</span>)}</div></div>
            </div>
            <h4>Score components</h4>
            <div className="component-list">
              {Object.entries(matchResult.components || {}).map(([key, item]) => (
                <div className="component-row" key={key}>
                  <div className="component-top"><strong>{key.replaceAll('_', ' ')}</strong><span>{item.score == null ? 'Not assessed' : `${item.score}%`} · Weight {item.weight}%</span></div>
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${Math.max(0, Math.min(100, item.score || 0))}%` }} /></div>
                  <p>{item.explanation}</p>
                </div>
              ))}
            </div>
                <p className="disclaimer">{matchResult.disclaimer || 'This score is an informational matching aid, not a hiring decision.'}</p>
              </section>
            )}

            {bulkMatchResults && (
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Ranked candidate comparison</h3>
                    <p>
                      {jobAnalysis?.job_title || 'Analyzed job'} ·
                      {' '}{bulkMatchResults.total_candidates} candidates evaluated
                    </p>
                  </div>
                  <span className="tag success">
                    {shortlistedFiles.length} shortlisted
                  </span>
                </div>

                <p className="disclaimer">
                  Scores are informational matching aids, not hiring decisions.
                  Review candidate evidence and use human oversight.
                </p>

                {bulkMatchResults.results
                  .filter((item) => item.status === 'success')
                  .map((item, index) => {
                    const match = item.match_result
                    const isShortlisted = shortlistedFiles.includes(item.filename)
                    const isExpanded = expandedBulkCandidate === item.filename

                    return (
                      <div className="panel" key={item.filename} style={{ marginBottom: 12 }}>
                        <div className="panel-heading">
                          <div>
                            <span className="eyebrow">RANK #{index + 1}</span>
                            <h3>{match.candidate_name || item.candidate_name || 'Candidate name unavailable'}</h3>
                            <p>{item.filename}</p>
                          </div>
                          <span className={`tag ${match.match_level === 'Strong' ? 'success' : match.match_level === 'Limited' ? 'warning' : ''}`}>
                            {match.match_level}
                          </span>
                        </div>

                        <div className="score-area">
                          <div className="score-circle">
                            <strong>{match.overall_score}%</strong>
                            <span>Match score</span>
                          </div>
                          <div>
                            <span className="eyebrow">MATCH EXPLANATION</span>
                            <p>{match.explanation}</p>
                          </div>
                        </div>

                        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                          <button
                            className={isShortlisted ? 'secondary-button' : 'primary-button'}
                            onClick={() => toggleShortlist(item.filename)}
                          >
                            {isShortlisted ? '✓ Shortlisted · Remove' : '+ Shortlist'}
                          </button>
                          <button
                            className="secondary-button"
                            onClick={() => toggleBulkCandidateDetails(item.filename)}
                          >
                            {isExpanded ? 'Hide details ↑' : 'View details ↓'}
                          </button>
                        </div>

                        {isExpanded && (
                          <div style={{ marginTop: 18 }}>
                            <h4>Required skills</h4>
                            <div className="profile-columns">
                              <div>
                                <h4>Matched</h4>
                                <div className="tag-list">
                                  {(match.skill_details?.matched_required || []).map((skill, i) => (
                                    <span className="tag success" key={i}>{skill}</span>
                                  ))}
                                </div>
                              </div>
                              <div>
                                <h4>Missing</h4>
                                <div className="tag-list">
                                  {(match.skill_details?.missing_required || []).map((skill, i) => (
                                    <span className="tag warning" key={i}>{skill}</span>
                                  ))}
                                </div>
                              </div>
                            </div>

                            <h4>Preferred skills</h4>
                            <div className="profile-columns">
                              <div>
                                <h4>Matched</h4>
                                <div className="tag-list">
                                  {(match.skill_details?.matched_preferred || []).map((skill, i) => (
                                    <span className="tag success" key={i}>{skill}</span>
                                  ))}
                                </div>
                              </div>
                              <div>
                                <h4>Missing</h4>
                                <div className="tag-list">
                                  {(match.skill_details?.missing_preferred || []).map((skill, i) => (
                                    <span className="tag" key={i}>{skill}</span>
                                  ))}
                                </div>
                              </div>
                            </div>

                            <h4>Score components</h4>
                            <div className="component-list">
                              {Object.entries(match.components || {}).map(([key, component]) => (
                                <div className="component-row" key={key}>
                                  <div className="component-top">
                                    <strong>{key.replaceAll('_', ' ')}</strong>
                                    <span>
                                      {component.score == null ? 'Not assessed' : `${component.score}%`}
                                      {' '}· Weight {component.weight}%
                                    </span>
                                  </div>
                                  <div className="progress-track">
                                    <div
                                      className="progress-fill"
                                      style={{ width: `${Math.max(0, Math.min(100, component.score || 0))}%` }}
                                    />
                                  </div>
                                  <p>{component.explanation}</p>
                                </div>
                              ))}
                            </div>
                            <p className="disclaimer">
                              {match.disclaimer || 'This score is an informational matching aid, not a hiring decision.'}
                            </p>
                          </div>
                        )}
                      </div>
                    )
                  })}

                {bulkMatchResults.results
                  .filter((item) => item.status === 'failed')
                  .map((item) => (
                    <div className="session-item" key={item.filename}>
                      <span className="status-dot" />
                      <div>
                        <strong>{item.filename}</strong>
                        <small className="tag warning">{item.error || 'Matching failed'}</small>
                      </div>
                    </div>
                  ))}

                {shortlistedFiles.length > 0 && (
                  <div className="panel" style={{ marginTop: 16 }}>
                    <h3>Shortlist ({shortlistedFiles.length})</h3>
                    {shortlistedFiles.map((filename) => (
                      <div className="session-item" key={filename}>
                        <span className="status-dot done" />
                        <div><strong>{filename}</strong></div>
                        <button className="secondary-button" onClick={() => toggleShortlist(filename)}>
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}
          </>
        )}
      </div>
    )
  }

  function renderPlaceholder(title, description) {
    return (
      <div className="page-column">
        <section className="page-intro"><span className="eyebrow">TALENTLENS AI</span><h2>{title}</h2><p>{description}</p></section>
        <section className="panel empty-state">
          <div className="empty-icon">◇</div>
          <h3>This module is planned</h3>
          <p>This area will become available when its backend and data model are implemented. No sample records are being displayed as real data.</p>
          <button className="secondary-button" onClick={() => navigate('dashboard')}>Back to dashboard</button>
        </section>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">T<span>L</span></div>
          <div><strong>talentlens<span>.ai</span></strong><small>RECRUITMENT INTELLIGENCE</small></div>
        </div>
        <div className="workspace-switch"><div className="workspace-avatar">T</div><div><strong>My workspace</strong><small>Personal workspace</small></div><span>⌄</span></div>
        <nav className="side-navigation">
          {['WORKSPACE', 'MANAGE'].map((group) => (
            <div className="nav-group" key={group}>
              <span className="nav-heading">{group}</span>
              {navigation.filter((item) => item.group === group).map((item) => (
                <button key={item.id} className={`nav-item ${activePage === item.id ? 'active' : ''}`} onClick={() => navigate(item.id)}>
                  <span className="nav-icon">{item.icon}</span>{item.label}
                  {item.id === 'screening' && candidate && <span className="nav-check">✓</span>}
                  {item.id === 'jobs' && jobAnalysis && <span className="nav-check">✓</span>}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card"><span>✦</span><strong>Building smarter hiring</strong><p>Understand the evidence behind every match.</p></div>
          <div className="user-profile"><div className="user-avatar">U</div><div><strong>Workspace user</strong><small>Local development</small></div><span>•••</span></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> <strong>{pageTitle}</strong></div>
          <div className="topbar-right"><span className="environment-label"><span /> Development</span><div className="top-avatar">U</div></div>
        </header>
        <div className="page-content">
          <div className="page-title-row"><div><span className="eyebrow">TALENTLENS AI WORKSPACE</span><h1>{pageTitle}</h1></div><span className="date-label">Recruitment workspace</span></div>

          {error && <div className="alert error-alert"><strong>Something went wrong</strong><span>{error}</span><button onClick={() => setError('')}>×</button></div>}
          {notice && <div className="alert success-alert"><strong>Success</strong><span>{notice}</span><button onClick={() => setNotice('')}>×</button></div>}

          {activePage === 'dashboard' && renderDashboard()}
          {activePage === 'screening' && renderScreening()}
          {activePage === 'jobs' && renderJobs()}
          {activePage === 'matching' && renderMatching()}
          {activePage === 'candidates' && renderPlaceholder('Candidates', 'Candidate history and profile management will be available after database integration.')}
          {activePage === 'knowledge' && renderPlaceholder('Knowledge base', 'A structured skills and occupation knowledge base will power richer job understanding and evidence analysis.')}
          {activePage === 'settings' && renderPlaceholder('Settings', 'Application configuration and service preferences will be managed here.')}
          <footer className="app-footer"><span>© 2026 TalentLens AI</span><span>Explainable recruitment intelligence · Human oversight matters</span></footer>
        </div>
      </main>
    </div>
  )
}

export default App
