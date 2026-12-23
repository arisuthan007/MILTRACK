import axios from 'axios'
const api=axios.create({baseURL:'/api',headers:{'Content-Type':'application/json'}})
api.interceptors.request.use(config=>{const token=localStorage.getItem('miltrack_token');if(token)config.headers.Authorization=`Bearer ${token}`;return config})
api.interceptors.response.use(r=>r,e=>{if(e.response?.status===401){localStorage.removeItem('miltrack_token');localStorage.removeItem('miltrack_user');if(window.location.pathname!='/login')window.location.href='/login'}return Promise.reject(e)})
export default api
