from itertools import product
import numpy as np

from projects.manipulator import embodiment_fixture_distributed as d


def test_integrated_line_load_agrees_with_hollow_prism_volume_quadrature():
    _,_,arm=next(d.frozen_arms())
    link=arm.link("forearm")
    section=link.genome.section
    alpha=np.array([.4,-1.2,3.])
    omega=np.array([2.,-1.,.8])
    effective=np.array([.3,-9.,.4])
    _,_,couple,force,moment=d.line_load(link,effective,omega,alpha)
    assert np.linalg.norm(couple)>0
    total_f=np.zeros(3)
    total_m=np.zeros(3)
    for sign,wall in ((1.,0.),(-1.,section.wall_thickness_m)):
        dims=np.array([link.length_m,section.outer_height_m-2*wall,section.outer_width_m-2*wall])
        weight=sign*d.DENSITY*np.prod(dims)/8
        for node in product((-1/np.sqrt(3),1/np.sqrt(3)),repeat=3):
            r=dims*np.array(node)/2+[link.length_m/2,0.,0.]
            f=weight*(effective-np.cross(alpha,r)-np.cross(omega,np.cross(omega,r)))
            total_f+=f
            total_m+=np.cross(r,f)
    np.testing.assert_allclose(force,total_f,atol=1e-12)
    np.testing.assert_allclose(moment,total_m,atol=1e-12)


def test_static_and_pure_axis_angular_acceleration_need_distinct_load_terms():
    _,_,arm=next(d.frozen_arms())
    link=arm.link("forearm")
    z=np.zeros(3)
    f0,slope,couple,f,m=d.line_load(link,np.array([0.,-9.,0.]),z,z)
    np.testing.assert_allclose(slope,z)
    np.testing.assert_allclose(couple,z)
    np.testing.assert_allclose(f,link.length_m*f0)
    np.testing.assert_allclose(m,np.cross([link.length_m/2,0.,0.],f))
    _,_,c,f,m=d.line_load(link,z,z,np.array([1.,0.,0.]))
    assert c[0]<0 and m[0]<0
    np.testing.assert_allclose(f,z,atol=1e-15)
