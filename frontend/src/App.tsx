import { useRef, useState, useEffect } from 'react';
import {
  Box, CssBaseline, ThemeProvider, createTheme,
  Typography, IconButton, List, ListItem, Checkbox,
  Chip, TextField, Button, CircularProgress,
  Tabs, Tab, Card, Menu,
  MenuItem, Select, FormControl, InputLabel, Slider, Snackbar, Alert
} from '@mui/material';
import type { SelectChangeEvent } from '@mui/material';
import {
  Add as AddIcon, Send as SendIcon,
  Close as CloseIcon, Description as DescriptionIcon, MoreVert as MoreVertIcon,
  Search as SearchIcon, HelpOutline as HelpOutlineIcon
} from '@mui/icons-material';

const m3Theme = createTheme({
  palette: {
    primary: { main: '#0A56D0' }, 
    background: { default: '#F3F6FC', paper: '#ffffff' }, 
  },
  typography: { fontFamily: 'Roboto, Helvetica, Arial, sans-serif' },
  shape: { borderRadius: 24 },
  components: {
    MuiCard: {
      styleOverrides: {
        root: { boxShadow: '0px 1px 3px 1px rgba(0, 0, 0, 0.05)', border: '1px solid #e0e4e8', borderRadius: 24 }
      }
    },
    MuiButton: {
      styleOverrides: {
        root: { textTransform: 'none', borderRadius: 24, fontWeight: 600 }
      }
    },
    MuiCheckbox: {
      styleOverrides: {
        root: {
          borderRadius: 2, 
          color: '#44474E',
          '&.Mui-checked': {
            color: '#0A56D0',
          },
          '& .MuiSvgIcon-root': {
            borderRadius: 2,
            fontSize: 24,
          }
        }
      }
    }
  }
});

export default function App() {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [inspectorTab, setInspectorTab] = useState(0);

  const [documents, setDocuments] = useState<string[]>([]);
  const [selectedDocs, setSelectedDocs] = useState<string[]>([]);
  const [promptVersion, setPromptVersion] = useState('Synthesis');
  const [topK, setTopK] = useState<number>(5);

  const [activeEvidence, setActiveEvidence] = useState<{ url: string, title: string } | null>(null);
  const [latestTrace, setLatestTrace] = useState<any>(null);

  const [hoveredDoc, setHoveredDoc] = useState<string | null>(null);
  const [menuAnchor, setMenuAnchor] = useState<null | HTMLElement>(null);
  const [menuDoc, setMenuDoc] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [toastMsg, setToastMsg] = useState('');

  const fetchDocs = () => {
    fetch('http://localhost:5000/documents')
      .then(res => res.json())
      .then(data => {
        if (data.status === 'ok') {
          setDocuments(data.documents);
          setSelectedDocs(data.documents);
        }
      })
      .catch(err => console.error('Error fetching documents:', err));
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploadingFile(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('http://localhost:5000/upload', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (data.status === 'ok') {
        setToastMsg(`Uploaded ${data.filename} successfully.`);
        fetchDocs();
      } else {
        setToastMsg(`Upload failed: ${data.error}`);
      }
    } catch (err) {
      console.error(err);
      setToastMsg('Error uploading file.');
    } finally {
      setUploadingFile(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDocToggle = (doc: string) => {
    setSelectedDocs(prev =>
      prev.includes(doc) ? prev.filter(d => d !== doc) : [...prev, doc]
    );
  };

  const handleSearch = async () => {
    if (!query) return;
    setLoading(true);
    setMessages(prev => [...prev, { role: 'user', content: query }]);

    try {
      const res = await fetch('http://localhost:5000/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query,
          prompt_version: promptVersion,
          selected_docs: selectedDocs,
          top_k: topK
        })
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: 'ai', ...data }]);
      if (data.trace) {
        setLatestTrace(data.trace);
      }
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, { role: 'ai', answer_data: { final_answer: 'Error fetching response' } }]);
    } finally {
      setLoading(false);
      setQuery('');
    }
  };

  const viewEvidence = (docFilename: string, pageNumber: number) => {
    let imageUrl = null;
    if (latestTrace && latestTrace.retrieved_chunks) {
      const chunk = latestTrace.retrieved_chunks.find(
        (c: any) => c.filename === docFilename && c.page_number === pageNumber  
      );
      if (chunk && chunk.image_base64) {
        imageUrl = `data:image/png;base64,${chunk.image_base64}`;
      }
    }

    setInspectorTab(0);
    if (imageUrl) {
      setActiveEvidence({ url: imageUrl, title: `${docFilename} - Page ${pageNumber}` });
    } else {
      setActiveEvidence({ url: '', title: `${docFilename} - Page ${pageNumber} (Image not available)` });
    }
  };

  const getDocTags = (index: number) => {
    const presets = [
      ['2022', 'NSW', 'NCC', 'Planning'],
      ['2021', 'NSW', 'NCC', 'Zoning'],
      ['2023', 'VIC', 'NCC', 'Performance'],
      ['2020', 'NSW', 'Local', 'Design'],
      ['2019', 'QLD', 'NCC', 'Planning']
    ];
    return presets[index % presets.length];
  };

  const openDocMenu = (event: React.MouseEvent<HTMLElement>, doc: string) => {
    setMenuAnchor(event.currentTarget);
    setMenuDoc(doc);
  };

  const closeDocMenu = () => {
    setMenuAnchor(null);
    setMenuDoc(null);  // keep this out to ensure we dont lose menuDoc before action is run immediately by state change, wait state change is async so it's fine, but let's clear it conditionally or carefully. Actually, let's keep it as is, but we need menuDoc in the async function. Wait. If closeDocMenu() clears menuDoc, then when we try to use menuDoc a millisecond later it might be gone? State changes are batched, so capturing `menuDoc` synchronously before calling `closeDocMenu` is safe.
  };

  const handleMenuAction = async (actionName: string) => {
    const targetDoc = menuDoc;
    closeDocMenu();
    if (!targetDoc) return;

    if (actionName === 'Delete resource') {
      const confirmed = window.confirm(`Are you sure you want to delete ${targetDoc}?`);
      if (!confirmed) return;
      try {
        const res = await fetch(`http://localhost:5000/documents/${encodeURIComponent(targetDoc)}`, { method: 'DELETE' });
        const data = await res.json();
        if (res.ok) {
          setToastMsg(`Deleted ${targetDoc}.`);
          fetchDocs();
        } else {
          setToastMsg(`Failed to delete: ${data.error}`);
        }
      } catch (e) {
        setToastMsg(`Error deleting resource.`);
      }
    } else if (actionName === 'Rename resource') {
      const newName = window.prompt(`Enter new name for ${targetDoc}:`, targetDoc);
      if (!newName || newName === targetDoc) return;
      try {
        const res = await fetch(`http://localhost:5000/documents/${encodeURIComponent(targetDoc)}/rename`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ new_filename: newName })
        });
        const data = await res.json();
        if (res.ok) {
          setToastMsg(`Renamed to ${data.new_filename}.`);
          fetchDocs();
        } else {
          setToastMsg(`Failed to rename: ${data.error}`);
        }
      } catch (e) {
        setToastMsg(`Error renaming resource.`);
      }
    } else {
      setToastMsg(`Feature '${actionName}' is not implemented yet.`);
    }
  };

  return (
    <ThemeProvider theme={m3Theme}>
      <CssBaseline />
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', display: 'flex', p: 0 }}>
        <Box sx={{ width: '100%', height: '100vh', display: 'flex', flexDirection: 'column' }}>
          
          {/* Top Header */}
          <Box sx={{ height: 64, px: 3, borderBottom: '1px solid #e0e4e8', bgcolor: '#ffffff', display: 'flex', alignItems: 'center' }}>
            {/* Left: Logo & Workspace */}
            <Box sx={{ display: 'flex', alignItems: 'center', width: 280, flexShrink: 0 }}>
              <Box sx={{ bgcolor: '#0A56D0', borderRadius: '50%', p: 0.5, mr: 1.5, display: 'flex' }}>
                <DescriptionIcon sx={{ color: 'white', fontSize: 18 }} />
              </Box>
              <Typography variant='subtitle1' sx={{ fontWeight: 600 }}>
                SpecGPT <Typography component="span" variant="body2" sx={{ color: 'text.secondary', ml: 1 }}>NSW Planning</Typography>
              </Typography>
            </Box>

            {/* Center: Search Hint */}
            <Box sx={{ flexGrow: 1, display: 'flex', justifyContent: 'center' }}>
              <Box sx={{ bgcolor: '#f0f4f9', px: 2, py: 0.75, borderRadius: 16, display: 'flex', alignItems: 'center', width: 400, color: 'text.secondary', fontSize: '0.875rem' }}>
                <SearchIcon sx={{ fontSize: 18, mr: 1 }} />
                Global search (Scope: NSW Planning)...
              </Box>
            </Box>

            {/* Right: Help */}
            <Box sx={{ width: 376, display: 'flex', justifyContent: 'flex-end', flexShrink: 0 }}>
              <IconButton size="small">
                <HelpOutlineIcon />
              </IconButton>
            </Box>
          </Box>

          {/* Main Content Area: 3-Column Split View */}
          <Box sx={{ display: 'flex', flexGrow: 1, overflow: 'hidden', gap: 2, p: 2 }}>

            {/* Left Panel: Sources */}
            <Card sx={{ width: 304, flexShrink: 0, display: 'flex', flexDirection: 'column' }}>
              <Box sx={{ p: 3, pb: 1 }}>
                <Typography variant='h6' fontWeight={500} gutterBottom>Sources</Typography>
                
                <input
                  type="file"
                  accept="application/pdf"
                  ref={fileInputRef}
                  style={{ display: 'none' }}
                  onChange={handleFileUpload}
                />
                <Button 
                  fullWidth 
                  variant="outlined" 
                  color="inherit" 
                  startIcon={uploadingFile ? <CircularProgress size={20} /> : <AddIcon />}
                  sx={{ mt: 1, py: 1.5, borderRadius: 12, borderColor: '#c7c7c7', justifyContent: 'center' }}
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploadingFile}
                >
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {uploadingFile ? 'Uploading...' : 'Add sources'}
                  </Typography>
                </Button>
              </Box>

              <Box sx={{ borderBottom: 1, borderColor: 'divider', px: 3, py: 1.5, display: 'flex', alignItems: 'center' }}>
                <Typography variant='body2' color='text.secondary' sx={{ flexGrow: 1 }}>
                  Select all sources
                </Typography>
                <Checkbox 
                  size="small" 
                  checked={documents.length > 0 && selectedDocs.length === documents.length}
                  onChange={(e) => {
                    if (e.target.checked) setSelectedDocs(documents);
                    else setSelectedDocs([]);
                  }}
                />
              </Box>

              {/* Scrollable list */}
              <Box sx={{ overflowY: 'auto', flexGrow: 1 }}>
                <List sx={{ px: 1 }}>
                  {documents.length === 0 && (
                    <ListItem><Typography variant='body2' color='text.secondary'>No sources added.</Typography></ListItem>
                  )}
                  {documents.map((doc, i) => (
                    <ListItem
                      key={i}
                      sx={{ borderRadius: 2, '&:hover': { bgcolor: '#f5f5f5' } }}
                      onMouseEnter={() => setHoveredDoc(doc)}
                      onMouseLeave={() => setHoveredDoc(null)}
                    >
                      <Box sx={{ display: 'flex', alignItems: 'center', width: '100%', gap: 1 }}>
                        <IconButton
                          size="small"
                          onClick={(e) => openDocMenu(e, doc)}
                          sx={{ mr: 0.5 }}
                        >
                          {hoveredDoc === doc ? (
                            <MoreVertIcon fontSize="small" />
                          ) : (
                            <DescriptionIcon color="error" sx={{ opacity: 0.6, fontSize: 20 }} />
                          )}
                        </IconButton>
                        <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minWidth: 0 }}>
                          <Typography variant="body2" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {doc}
                          </Typography>
                          <Box sx={{ mt: 0.5, display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                            {getDocTags(i).map((tag) => (
                              <Chip key={tag} label={tag} size="small" sx={{ borderRadius: 12, bgcolor: '#eef2f7', fontWeight: 500, height: 22 }} />
                            ))}
                          </Box>
                        </Box>
                        <Checkbox
                          size='small'
                          checked={selectedDocs.includes(doc)}
                          onChange={() => handleDocToggle(doc)}
                        />
                      </Box>
                    </ListItem>
                  ))}
                </List>
              </Box>

              <Menu
                anchorEl={menuAnchor}
                open={Boolean(menuAnchor)}
                onClose={closeDocMenu}
                PaperProps={{ sx: { borderRadius: 2, minWidth: 180, p: 0.5 } }}
              >
                <MenuItem onClick={() => handleMenuAction('Rename resource')}>Rename resource</MenuItem>
                <MenuItem onClick={() => handleMenuAction('Delete resource')}>Delete resource</MenuItem>
                <MenuItem onClick={() => handleMenuAction('Add tag')}>Add tag</MenuItem>
              </Menu>
            </Card>

            {/* Center Panel: Chat */}
            <Card sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', minWidth: 400 }}>
              <Box sx={{ p: 4, pb: 2, display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h4" fontWeight={400} gutterBottom>
                  Draft Workspace
                </Typography>
                <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 1 }}>
                  "Evidence-first answers with traceable citations. Every claim links back to the source."
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {selectedDocs.length} sources active
                </Typography>
              </Box>
              
              <Box sx={{ flexGrow: 1, overflowY: 'auto', p: 4, pt: 1 }}>
                {messages.length === 0 ? (
                  <Typography variant='body1' sx={{ color: 'text.secondary', mt: 2 }}>
                    Welcome to your workspace. Try asking a question about the active sources below.
                  </Typography>
                ) : (
                  messages.map((m, idx) => (
                    <Box key={idx} sx={{ mb: 4, maxWidth: '100%' }}>
                      {m.role === 'user' ? (
                        <Box sx={{ display: 'flex', justifyContent: 'flex-end' }}>
                          <Box sx={{ bgcolor: '#e3f2fd', color: '#1a1a1a', p: 2, borderRadius: 4, borderTopRightRadius: 1, maxWidth: '80%' }}>
                            <Typography variant='body1'>{m.content}</Typography>    
                          </Box>
                        </Box>
                      ) : (
                        <Box sx={{ display: 'flex' }}>
                          <Box sx={{ bgcolor: 'transparent', maxWidth: '95%' }}>
                            <Typography variant='body1' sx={{ mb: 2, lineHeight: 1.7 }}>{m.answer_data?.final_answer}</Typography>

                            {m.answer_data?.key_points && m.answer_data.key_points.length > 0 && (
                              <Box sx={{ mb: 2 }}>
                                <List sx={{ pl: 2, listStyleType: 'disc' }}>
                                  {m.answer_data.key_points.map((pt: any, i: number) => (
                                    <ListItem key={i} sx={{ display: 'list-item', py: 0.5, pl: 0 }}>
                                      <Typography variant='body1' sx={{ lineHeight: 1.6 }}>{pt}</Typography>
                                    </ListItem>
                                  ))}
                                </List>
                              </Box>
                            )}

                            {m.answer_data?.unknowns && m.answer_data.unknowns.length > 0 && (
                              <Box sx={{ mb: 2, p: 2, bgcolor: '#fff4e5', borderRadius: 2, border: '1px solid #ffe0b2' }}>       
                                <Typography variant='subtitle2' fontWeight={600} color='#e65100' sx={{ mb: 1 }}>Limitations / Unknowns:</Typography>
                                <List dense disablePadding sx={{ pl: 2, listStyleType: 'circle', color: '#e65100' }}>
                                  {m.answer_data.unknowns.map((pt: any, i: number) => (
                                    <ListItem key={i} sx={{ display: 'list-item', py: 0 }}>
                                      <Typography variant='body2'>{pt}</Typography>
                                    </ListItem>
                                  ))}
                                </List>
                              </Box>
                            )}

                            {m.answer_data?.citations && m.answer_data.citations.length > 0 && (
                              <Box sx={{ mt: 3, display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                                {m.answer_data.citations.map((cit: any, i: number) => (
                                  <Chip
                                    key={i}
                                    label={`Doc: ${cit.filename} [p.${cit.page_number}]`}
                                    size='medium'
                                    sx={{ borderRadius: 1.5, bgcolor: '#f0f4f9', 
                                      fontWeight: 500, color: '#444', 
                                      '&:hover': { bgcolor: '#e1e5ea' }, 
                                      cursor: 'pointer' }}
                                    onClick={() => viewEvidence(cit.filename, cit.page_number)}
                                  />
                                ))}
                              </Box>
                            )}
                          </Box>
                        </Box>
                      )}
                    </Box>
                  ))
                )}
              </Box>

              {/* Chat Input Pill */}
              <Box sx={{ p: 3, pt: 1 }}>
                <Box sx={{ 
                    display: 'flex', alignItems: 'center', 
                    bgcolor: '#f0f4f9', borderRadius: 24, px: '20px', pt: '12px', pb: '20px',
                    border: '1px solid #e0e0e0',
                    transition: 'all 0.2s',
                    '&:focus-within': { bgcolor: '#ffffff', borderColor: '#4285f4', boxShadow: '0 0 0 1px #4285f4' }
                  }}>
                  <TextField
                    fullWidth multiline maxRows={5} placeholder='Start typing...'
                    value={query} onChange={(e) => setQuery(e.target.value)}      
                    onKeyPress={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSearch(); } }}
                    variant="standard"
                    disabled={loading}
                    InputProps={{ 
                      disableUnderline: true, 
                      sx: { py: 1, px: 0 }
                    }} 
                  />
                  <Box sx={{ display: 'flex', alignItems: 'center', pl: 2 }}>
                    <Typography variant="caption" sx={{ color: 'text.secondary', mr: 2, whiteSpace: 'nowrap' }}>
                      {selectedDocs.length} sources
                    </Typography>
                    <IconButton 
                      onClick={handleSearch} 
                      disabled={loading || !query.trim()}
                      sx={{ 
                        bgcolor: (query.trim() && !loading) ? 'primary.main' : 'rgba(0,0,0,0.04)', 
                        color: (query.trim() && !loading) ? 'white' : 'inherit', 
                        padding: 1,
                        '&:hover': { bgcolor: (query.trim() && !loading) ? 'primary.dark' : 'rgba(0,0,0,0.04)' } 
                      }}
                    >
                      {loading ? <CircularProgress size={20} color='inherit' /> : <SendIcon fontSize="small" />}
                    </IconButton>
                  </Box>
                </Box>
              </Box>
            </Card>

            {/* Right Panel: Evidence & Controls */}
            <Card sx={{ width: 400, flexShrink: 0, display: 'flex', flexDirection: 'column' }}>
              <Tabs value={inspectorTab} onChange={(_, v) => setInspectorTab(v)} variant='fullWidth' sx={{ borderBottom: 1, borderColor: 'divider' }}>
                <Tab label='Evidence' sx={{ textTransform: 'none', fontWeight: 600 }} />
                <Tab label='Prompt' sx={{ textTransform: 'none', fontWeight: 600 }} />
                <Tab label='Trace' sx={{ textTransform: 'none', fontWeight: 600 }} />
              </Tabs>
              
              <Box sx={{ p: 3, flexGrow: 1, overflowY: 'auto' }}>
                {/* Evidence Tab */}
                {inspectorTab === 0 && (
                  <Box>
                    <Typography variant='subtitle2' sx={{ mb: 1.5, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontWeight: 600 }}>
                      Visual Evidence
                      {activeEvidence && (
                        <IconButton size="small" onClick={() => setActiveEvidence(null)}>
                          <CloseIcon fontSize="small"/>
                        </IconButton>
                      )}
                    </Typography>
                    {activeEvidence && activeEvidence.url ? (
                      <Box sx={{ mt: 2 }}>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          {activeEvidence.title}
                        </Typography>
                        <Box sx={{ border: '1px solid #e0e0e0', borderRadius: 2, overflow: 'hidden', display: 'flex' }}>
                          <img src={activeEvidence.url} alt="Evidence" style={{ width: '100%', display: 'block' }} />
                        </Box>
                      </Box>
                    ) : (
                      <Box sx={{ height: 200, bgcolor: '#f5f5f5', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', borderRadius: 2, border: '1px dashed #ccc' }}>
                        <Typography color='text.secondary' variant="body2">Select a citation chip to view PDF</Typography>
                        {activeEvidence && <Typography color='error' variant='caption' sx={{ mt: 1 }}>{activeEvidence.title}</Typography>}
                      </Box>
                    )}
                  </Box>
                )}

                {/* Prompt Settings Tab */}
                {inspectorTab === 1 && (
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 4 }}> 
                    <Typography variant='subtitle2' fontWeight={600}>Generation Settings</Typography>
                    
                    <FormControl fullWidth size="small">
                      <InputLabel>Prompt Variant</InputLabel>
                      <Select
                        value={promptVersion}
                        label="Prompt Variant"
                        onChange={(e: SelectChangeEvent) => setPromptVersion(e.target.value)}
                        sx={{ borderRadius: 2 }}
                      >
                        <MenuItem value="Fact">Fact-Finding</MenuItem>
                        <MenuItem value="Synthesis">Synthesis</MenuItem>
                        <MenuItem value="Multimodal">Multimodal</MenuItem>        
                      </Select>
                    </FormControl>
                    
                    <Box>
                      <Typography variant="body2" gutterBottom fontWeight={500}>Top K Retrieval ({topK})</Typography>
                      <Slider
                        value={topK}
                        min={1} max={10} step={1}
                        onChange={(_, newVal) => setTopK(newVal as number)}       
                        valueLabelDisplay="auto"
                      />
                    </Box>
                  </Box>
                )}

                {/* Trace Tab */}
                {inspectorTab === 2 && (
                  <Box>
                    <Typography variant='subtitle2' sx={{ mb: 1.5, fontWeight: 600 }}>Execution Trace</Typography>
                    {latestTrace ? (
                      <Box sx={{ bgcolor: '#f8f9fa', p: 1.5, borderRadius: 2, fontSize: '0.8rem', overflowX: 'auto', border: '1px solid #eee' }}>
                        <pre style={{ margin: 0, color: '#333', fontFamily: 'monospace' }}>
                          {JSON.stringify({ ...latestTrace, retrieved_chunks: latestTrace.retrieved_chunks?.map((c: any) => ({ ...c, image_base64: '[BASE64_IMAGE_OMITTED]' })) }, null, 2)}
                        </pre>
                      </Box>
                    ) : (
                      <Typography variant="body2" color="text.secondary">Run a query to view execution parameters and trace logs.</Typography>
                    )}
                  </Box>
                )}
              </Box>
            </Card>
          </Box>

          {/* Footer Disclaimer */}
          <Box sx={{ mt: 0, pb: 0, textAlign: 'center' }}>
            <Typography variant="caption" color="text.secondary">
              SpecGPT can be inaccurate; please double check its responses.
            </Typography>
          </Box>
        </Box>
      </Box>

      <Snackbar open={!!toastMsg} autoHideDuration={6000} onClose={() => setToastMsg('')}>
        <Alert onClose={() => setToastMsg('')} severity='info' variant='filled' sx={{ borderRadius: 2 }}>
          {toastMsg}
        </Alert>
      </Snackbar>
    </ThemeProvider>
  );
}
