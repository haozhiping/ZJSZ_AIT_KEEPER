import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Login from '../views/Login.vue'
import EcommerceService from '../views/EcommerceService.vue'
import KnowledgeBase from '../views/KnowledgeBase.vue'
import ExpertService from '../views/ExpertService.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: Home,
      meta: { requiresAuth: true }
    },
    {
      path: '/login',
      name: 'login',
      component: Login
    },
    {
      path: '/register',
      name: 'register',
      component: Login
    },
    {
      path: '/ecommerce',
      name: 'ecommerce',
      component: EcommerceService
    },
    {
      path: '/knowledge',
      name: 'knowledge',
      component: KnowledgeBase,
      meta: { requiresAuth: true }
    },
    {
      path: '/expert/:id',
      name: 'expert',
      component: ExpertService,
      meta: { requiresAuth: true }
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  
  // 如果已登录用户访问登录或注册页，跳转到首页
  if ((to.path === '/login' || to.path === '/register') && token) {
    next('/')
    return
  }
  
  // 如果未登录用户访问需要认证的页面，跳转到登录页
  if (!token && to.path !== '/login' && to.path !== '/register') {
    next('/login')
    return
  }
  
  next()
})

export default router 