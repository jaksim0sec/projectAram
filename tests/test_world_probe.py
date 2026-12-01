import math
import unittest
from aram_runtime.world_probe import World, runtime_trial, evaluate, COST


class WorldProbeTests(unittest.TestCase):
    def test_q_depends_on_acquisition_not_bit_values(self):
        q1,t=runtime_trial(World((0,0),0))
        q2,_=runtime_trial(World((1,1),0))
        q3,_=runtime_trial(World((0,1),1))
        self.assertEqual(q1,q2)
        self.assertGreater(q1[1],q1[0])
        self.assertGreater(q3[0],q3[1])
        self.assertEqual(t["steps"][-1]["after"]["q"],q1)
        self.assertEqual(len(t["steps"]),2)

    def test_independent_objective_and_control_groups(self):
        w=World((0,1),0)
        self.assertAlmostEqual(w.utility(1),math.log(2)-COST)
        self.assertEqual(w.utility(0),-COST)
        self.assertEqual(w.utility(None),0.)
        result=evaluate(seed=41,trials=64)
        s=result["mean_utility"]
        self.assertAlmostEqual(s["q"],s["full_history_oracle"])
        self.assertAlmostEqual(s["q"],s["history_summary"])
        self.assertGreater(s["q"],s["no_history"])
        self.assertGreater(s["q"],s["shuffled_q"])
        self.assertGreater(s["q"],s["stop"])
        print("V1 independent toy-world probe:",result)

if __name__=="__main__": unittest.main()
